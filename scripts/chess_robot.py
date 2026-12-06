#!/usr/bin/env python3

import rospy
import intera_interface
from intera_motion_interface import (
    MotionTrajectory,
    MotionWaypoint,
    MotionWaypointOptions
)
from intera_motion_msgs.msg import TrajectoryOptions
from geometry_msgs.msg import PoseStamped
from geometry_msgs.msg import Pose, Point
from wsg_gripper import WSG
import yaml
import json
import cv2
from cv_bridge import CvBridge, CvBridgeError
import numpy as np

class Chessrobot(object):
    """
    A Class for controlling movements of the chess robot arm
    ...
    Attributes:
    ---
    upper_hand_z : float
        height of the hand at the upper position e.g. after lifting up a piece
    lower_hand_z : float
        height of the hand at the lower position e.g. before grabbing a piece
    hand_camera_z : float
        height to take photo from the Sawyer hand camera
    gripper : object
        the object to control WSG gripper
    cameras : object
        the Cameras object from the intera_interface to control cameras
    headdisplay : object
        the HeadDisplay object from the intera_interface to send picture to Sawyer's display screen
    is_waiting_for_turn : bool
        is True if robot is waiting for human to make a move
    
    Methods:
    ---
    manual_calibration()
        perform manual calibration by using zero gravity mode and moving finger to the corners. Note: Corner notations are currently wrong and do not match real chessboard

    isCalibrated()
        getter function, returns True if corner coordinates are saved

    go_to_square(letter, number)
        move finger to position above chessboard square, using upper_hand_z as height

    save_corner_coordinates(yml_file_path)
        write calibrated corner coordinates to a yml file

    load_corner_coordinates(yml_file_path)
        load pre-calibrated corner coordinates from a yml file 

    go_to_camera_wait_position()
        Not used!

    take_camera_snapshot()
        Not finished, not used!

    init_gripper()
        prepares the gripper by opening it (important!)

    move_chess_piece(letter_start, number_start, letter_end, number_end)
        use pick and place to move chess piece from start square to end square

    remove_chess_piece(letter, number)
        use pick and place to move a chess piece from a square to outside the board

    go_to_waiting_position()
        move hand to a position that does not block the mounted external overhead camera

    display_image(png_path)
        displays an image on the Sawyer head display

    wait_for_turn()
        wait for human to make and confirm a move

    """

    def __init__(self):
        self._limb = intera_interface.Limb()
        self._navigator = intera_interface.Navigator()
        self._a1 = Point()
        self._h1 = Point()
        self._h8 = Point()
        self._a8 = Point()
        self._saved_a1 = False
        self._saved_h1 = False
        self._saved_h8 = False
        self._saved_a8 = False
        self.upper_hand_z = 0.3
        self.lower_hand_z = 0.2
        self.hand_camera_z = 0.65
        self.gripper = WSG(TCP_IP="169.254.7.50", TCP_PORT=30000)
        self.cameras = intera_interface.Cameras()
        self.headdisplay = intera_interface.HeadDisplay()
        self.is_waiting_for_turn = False

    def _record_position_h1(self, value):
        if value and not self._saved_h1:
            self._h1 = self._limb.tip_state("right_hand").pose.position
            print(self._h1)
            self._saved_h1 = True

    def _record_position_h8(self, value):
        if value and not self._saved_h8:
            self._h8 = self._limb.tip_state("right_hand").pose.position
            print(self._h8)
            self._saved_h8 = True


    def _record_position_a8(self, value):
        if value and not self._saved_a8:
            self._a8 = self._limb.tip_state("right_hand").pose.position
            print(self._a8)
            self._saved_a8 = True


    def _calculate_position_a1(self):
        #assuming a1 is reflection of h8 through the diagonal y = mx + b
        if self._saved_h1 and self._saved_h8 and self._saved_a8:
            print("h8.x = " + str(self._h8.x))
            print("h8.y = " + str(self._h8.y))
            m = (self._h1.y - self._a8.y) / (self._h1.x - self._a8.x)
            b = self._h1.y - (m*self._h1.x)
            x = self._h8.x
            y = self._h8.y
            self._a1.x = (x*(1-m**2) + 2*m*(y-b)) / (1+m**2)
            self._a1.y = (y*(m**2-1) - 2*(-m*x-b)) / (1+m**2)
            self._a1.z = 0.4
            self._saved_a1 = True
        else:
            print("Need H1, H8, A8 to calculate A1")
            return


    def manual_calibration(self):
        """
        Performs manual calibration to save x and y coordinates. Height (z) does not matter.
        Use zero gravity mode to move the finger to H1, H8, A8, each time pressing the large wheel button on the robot arm to confirm
        A1 coordinates will be computed implicitly after having the other 3 corners.
        """
        
        rospy.loginfo("Manually calibrating chessboard...")
        print("Move gripper to H1 and press wheel button")
        wheelbutton_id_h1 = self._navigator.register_callback(self._record_position_h1, "right_button_ok")
        while not rospy.is_shutdown() and not self._saved_h1:
            rospy.sleep(1.0)
        print("Move gripper to H8 and press wheel button")
        wheelbutton_id_h8 = self._navigator.register_callback(self._record_position_h8, "right_button_ok")
        while not rospy.is_shutdown() and not self._saved_h8:
            rospy.sleep(1.0)
        print("Move gripper to A8 and press wheel button")
        wheelbutton_id_a8 = self._navigator.register_callback(self._record_position_a8, "right_button_ok")
        while not rospy.is_shutdown() and not self._saved_a8:
            rospy.sleep(1.0)
        self._calculate_position_a1()

        #debug
        print("MANUAL CALIBRATION FINISHED")
        print("---A1---")
        print(self._a1)
        print("---H1---")
        print(self._h1)
        print("---H8---")
        print(self._h8)
        print("---A8---")
        print(self._a8)

    def isCalibrated(self):
        """
        Getter function, returns True if all 4 corner coordinates are saved. 
        """
        
        return self._saved_a1 and self._saved_h1 and self._saved_h8 and self._saved_a8

    def _go_to_cartesian_coordinates(self, x, y, z=0.4, tip="right_hand"):
        traj_opts = TrajectoryOptions()
        traj_opts.interpolation_type = TrajectoryOptions.CARTESIAN
        traj = MotionTrajectory(trajectory_options=traj_opts, limb=self._limb)

        # corner_distance for smooth waypoint transitions
        wpt_opts = MotionWaypointOptions(max_linear_speed=0.2,
                                         max_linear_accel=0.2,
                                         max_rotational_speed=0.785,
                                         max_rotational_accel=0.785,
                                         max_joint_speed_ratio=0.2,
                                         max_joint_accel=[1.5, 1.5, 3.0, 3.0, 3.0, 3.0, 3.0],
                                         corner_distance=0.06)
        waypoint = MotionWaypoint(options=wpt_opts.to_msg(), limb=self._limb)

        #first move to the correct height and vertical hand position
        pose = self._limb.tip_state(tip).pose
        pose.position.z = z
        pose.orientation.x = 0
        pose.orientation.y = 1
        pose.orientation.z = 0
        pose.orientation.w = 0
        poseStamped = PoseStamped()
        poseStamped.pose = pose
        #use the current joint angles as bias
        waypoint.set_cartesian_pose(poseStamped, "right_hand", self._limb.joint_ordered_angles())
        traj.append_waypoint(waypoint.to_msg())

        #then move to the goal
        pose.position.x = x
        pose.position.y = y
        pose.position.z = z
        poseStamped = PoseStamped()
        poseStamped.pose = pose
        waypoint.set_cartesian_pose(poseStamped, "right_hand")
        traj.append_waypoint(waypoint.to_msg())

        #execute trajectory
        result = traj.send_trajectory(timeout=None)
        if result is None:
            rospy.logerr('Trajectory FAILED to send')
            return

        if result.result:
            rospy.loginfo('Motion controller successfully finished the trajectory!')
        else:
            rospy.logerr('Motion controller failed to complete the trajectory with error %s',
                         result.errorId)

    def _go_to_square_old(self, letter, number):
        if self.isCalibrated():
            letter_dict = {'A':1.0, 'B': 2.0, 'C':3.0, 'D':4.0, 'E':5.0, 'F':6.0, 'G':7.0, 'H':8.0}
            letter_to_int = letter_dict[letter]
            print("letter_to_int = " + str(letter_to_int))
            print("self._h8.x = " + str(self._h8.x))
            print("self._h8.y = " + str(self._h8.y))
            # square A_number
            aj_x = ((7-(number-1))*self._a1.x + (number-1)*self._a8.x) / 7.0
            aj_y = ((7-(number-1))*self._a1.y + (number-1)*self._a8.y) / 7.0

            # square H_number
            hj_x = ((7-(number-1))*self._h1.x + (number-1)*self._h8.x) / 7.0
            hj_y = ((7-(number-1))*self._h1.y + (number-1)*self._h8.y) / 7.0

            x_goal = ((7-(letter_to_int-1))*aj_x + (letter_to_int-1)*hj_x) / 7.0
            y_goal = ((7-(letter_to_int-1))*aj_y + (letter_to_int-1)*hj_y) / 7.0
            print("Moving to square " + letter + str(number) + ", x = " + str(x_goal) + ", y = " + str(y_goal))
            self._go_to_cartesian_coordinates(x_goal, y_goal, 0.35)
            return
        else:
            print("Please calibrate chessboard coordinates!")

    def _bilinear_interpolation(self, x, y, points):
        '''Interpolate (x,y) from values associated with four points.

        The four points are a list of four triplets:  (x, y, value).
        The four points can be in any order.  They should form a rectangle.

            _bilinear_interpolation(12, 5.5,
            ...                        [(10, 4, 100),
            ...                         (20, 4, 200),
            ...                         (10, 6, 150),
            ...                         (20, 6, 300)])
            165.0

        '''
        # See formula at:  http://en.wikipedia.org/wiki/Bilinear_interpolation

        points = sorted(points)  # order points by x, then by y
        (x1, y1, q11), (_x1, y2, q12), (x2, _y1, q21), (_x2, _y2, q22) = points

        if x1 != _x1 or x2 != _x2 or y1 != _y1 or y2 != _y2:
            raise ValueError('points do not form a rectangle')
        #if not x1 <= x <= x2 or not y1 <= y <= y2:
        #    raise ValueError('(x, y) not within the rectangle')

        return (q11 * (x2 - x) * (y2 - y) +
                q21 * (x - x1) * (y2 - y) +
                q12 * (x2 - x) * (y - y1) +
                q22 * (x - x1) * (y - y1)
                ) / ((x2 - x1) * (y2 - y1) + 0.0)

    def go_to_square(self, letter, number):
        """
        Helper function, move hand to a position above the chessboard square. The height is determined by self.upper_hand_z
        ...
        Arguments
        ----
        letter : char
            ranging from 'A' to 'H'
        number : int
            for pick and place typically integers from 1 to 8, but can take any float (e.g. to move outside the board, between squares, etc.)
        """

        if self.isCalibrated():
            letter_dict = {'A':1.0, 'B': 2.0, 'C':3.0, 'D':4.0, 'E':5.0, 'F':6.0, 'G':7.0, 'H':8.0}
            letter_to_int = letter_dict[letter]
            corners_x = [(1, 1, self._a1.x), (8, 1, self._h1.x), (8, 8, self._h8.x), (1, 8, self._a8.x)]
            corners_y = [(1, 1, self._a1.y), (8, 1, self._h1.y), (8, 8, self._h8.y), (1, 8, self._a8.y)]

            x_goal = self._bilinear_interpolation(letter_to_int, number, corners_x)
            y_goal = self._bilinear_interpolation(letter_to_int, number, corners_y)

            print("Moving to square " + letter + str(number) + ", x = " + str(x_goal) + ", y = " + str(y_goal))

            self._go_to_cartesian_coordinates(x_goal, y_goal, self.upper_hand_z)
        else:
            print("Please calibrate chessboard coordinates!")

    def save_corner_coordinates(self, yml_file_path="corner_coordinates.yml"):
        if self.isCalibrated():
            data = dict(
                A1=(self._a1.x, self._a1.y),
                A8=(self._a8.x, self._a8.y),
                H1=(self._h1.x, self._h1.y),
                H8=(self._h8.x, self._h8.y)
            )
            with open(yml_file_path, 'w') as outfile:
                yaml.dump(data, outfile, default_flow_style=False)
        else:
            print("Please calibrate chessboard coordinates!")

    def load_corner_coordinates(self, yml_file_path):
        with open(yml_file_path) as file:
            data = yaml.load(file)
            self._a1.x, self._a1.y = data["A1"]
            self._saved_a1 = True
            self._a8.x, self._a8.y = data["A8"]
            self._saved_a8 = True
            self._h1.x, self._h1.y = data["H1"]
            self._saved_h1 = True
            self._h8.x, self._h8.y = data["H8"]
            self._saved_h8 = True
        return


    def go_to_camera_wait_position(self):
        """
        Prepares hand position to point hand camera downwards
        (NOT USED IN PROJECT)
        """
        
        if self.isCalibrated():
            corners_x = [(1, 1, self._a1.x), (8, 1, self._h1.x), (8, 8, self._h8.x), (1, 8, self._a8.x)]
            corners_y = [(1, 1, self._a1.y), (8, 1, self._h1.y), (8, 8, self._h8.y), (1, 8, self._a8.y)]
            camera_pose = Pose()
            camera_pose.position.x = self._bilinear_interpolation(4.5, 4.5, corners_x)
            camera_pose.position.y = self._bilinear_interpolation(4.5, 4.5, corners_y)
            camera_pose.position.z = self.hand_camera_z
            camera_pose.orientation.x = 0
            camera_pose.orientation.y = 1
            camera_pose.orientation.z = 0
            camera_pose.orientation.w = 0
            camera_joint_angles = self._limb.ik_request(camera_pose, "right_hand_camera")
            camera_joint_angles = list(camera_joint_angles.values())

            self._raise_hand()
            print("Moving camera to chessboard center...")
            print(camera_joint_angles)

            traj_opts = TrajectoryOptions()
            traj_opts.interpolation_type = TrajectoryOptions.JOINT
            traj = MotionTrajectory(trajectory_options=traj_opts, limb=self._limb)
            wpt_opts = MotionWaypointOptions(max_linear_speed=0.1,
                                             max_linear_accel=0.1,
                                             max_rotational_speed=0.785,
                                             max_rotational_accel=0.785,
                                             max_joint_speed_ratio=0.2,
                                             max_joint_accel=[1.5, 1.5, 3.0, 3.0, 3.0, 3.0, 3.0])
            waypoint = MotionWaypoint(options=wpt_opts.to_msg(), limb=self._limb)

            current_joint_angles = self._limb.joint_ordered_angles()
            waypoint.set_joint_angles(joint_angles=current_joint_angles)
            traj.append_waypoint(waypoint.to_msg())

            waypoint.set_joint_angles(joint_angles=camera_joint_angles)
            traj.append_waypoint(waypoint.to_msg())

            result = traj.send_trajectory()
            if result is None:
                rospy.logerr('Trajectory FAILED to send')
                return

            if result.result:
                rospy.loginfo('Motion controller successfully finished the trajectory!')
            else:
                rospy.logerr('Motion controller failed to complete the trajectory with error %s',
                             result.errorId)

            return


    def take_camera_snapshot(self):
        """
        NOT USED
        """

        self.cameras.set_cognex_strobe(True)
        rospy.sleep(1.5)
        self.cameras.set_cognex_strobe(False)
        return


    def _lower_hand(self):
        pose = self._limb.tip_state("right_hand").pose
        x = pose.position.x
        y = pose.position.y
        self._go_to_cartesian_coordinates(x, y, self.lower_hand_z)

    def _raise_hand(self):
        pose = self._limb.tip_state("right_hand").pose
        x = pose.position.x
        y = pose.position.y
        self._go_to_cartesian_coordinates(x, y, self.upper_hand_z)


    def init_gripper(self):
        """
        Opens the gripper to 5cm width
        """

        self.gripper.move(50)

    def _grab(self):
        self.gripper.grip(5)
        return


    def _ungrab(self):
        self.gripper.release()
        return


    def move_chess_piece(self, letter_start, number_start, letter_end, number_end):
        """
        Use pick and place to move a piece from start square to end square.
        ...
        Argumemts
        ---
        letter_start : char
            from 'A' to 'H'
        
        number_start : int
            use integers from 1 to 8 for intended purpose
        
        letter_end : char
            from 'A' to 'H'

        number_end : int
            use integers from 1 to 8 for intended purpose
        """

        self.go_to_square(letter_start, number_start)
        self._lower_hand()
        self._grab()
        self.go_to_square(letter_end, number_end)
        self._lower_hand()
        self._ungrab()

    def remove_chess_piece(self, letter, number):
        """
        Use pick and place to move a chess piece from a square to point (E, -2) outside the chessboard
        ...
        Arguments:
        ---
        letter : char
            from 'A' to 'H'
        
        number : int
            only use from 1 to 8

        """

        self.go_to_square(letter, number)
        self._lower_hand()
        self._grab()
        self.go_to_square('E', -2)
        self._lower_hand()
        self._ungrab()

    def go_to_waiting_position(self):
        """
        Moves hand to position (E, -2) so that the camera view is not blocked 
        """
        
        self.go_to_square('E', -2)

    def display_image(self, png_path):
        """
        Displays an image on the Sawyer display screen
        ...
        Arguments
        ---
        png_path : str
            the path of the png image to be displayed
        """

        self.headdisplay.display_image(png_path)

    def _wait_button_callback(self, value):
        if value and self.is_waiting_for_turn:
            self.is_waiting_for_turn = False
            print("Robot's turn, pls do not block camera view")
            rospy.sleep(2.0)

    def wait_for_turn(self):
        """
        Wait for human to move and confirm by pressing the large wheel button on the robot arm
        """

        self.is_waiting_for_turn = True
        print("Waiting for move... Pls click WHEEL BUTTON when done.")
        id = self._navigator.register_callback(self._wait_button_callback, "right_button_ok")
        try:
            while self.is_waiting_for_turn and not rospy.is_shutdown():
                rospy.sleep(1.0)
        except KeyboardInterrupt:
            print("Interrupted!")
            raise KeyboardInterrupt

def main():
    """
    An example sequence
    """

    rospy.init_node("chess_robot_example", anonymous=True)
    chessrobot = Chessrobot()
    chessrobot.init_gripper()
    #chessrobot.display_image("output.png")
    #chessrobot.manual_calibration()
    chessrobot.load_corner_coordinates("table_corner_preset.yml")
    rospy.sleep(1)
    #go to 4 corners
    chessrobot.go_to_square('H', 1)
    chessrobot.go_to_square('H', 8)
    chessrobot.go_to_square('A', 8)
    chessrobot.go_to_square('A', 1)
    rospy.sleep(1)

    #pick and place example
    chessrobot.move_chess_piece('F', 4, 'C', 7)
    chessrobot.go_to_camera_wait_position()
    chessrobot.take_camera_snapshot()
    chessrobot.remove_chess_piece('G', 6)
    chessrobot.move_chess_piece('D', 3, 'G', 6)
    chessrobot.go_to_square('H', 1)
    #chessrobot.save_corner_coordinates()

if __name__ == "__main__":
    main()