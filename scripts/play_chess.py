#!/usr/bin/env python3
from chess_robot import Chessrobot
from perceptionClass import CvPerception
from cam_oak_d_pro_lib import acquire_image_hq
from chess_core_lib import create_chess_move_and_vis, chess_vis
import rospy
from main_gui import Gui
import threading
from plyer import notification

keep_playing = True

def press_enter_to_kill_thread():
    global keep_playing
    input()
    print("Interrupting game loop...")
    keep_playing = False


def main():
    """
    Main script of the chess game
    """

    #run GUI in parallel
    gui_thread = threading.Thread(target=Gui)
    gui_thread.start()

    threading.Thread(target=press_enter_to_kill_thread, args=(), name="press_enter_to_kill", daemon=True).start()

    # toDo: initialize the gripper, if the communication doesnt work, interrupt!
    rospy.init_node("sawyer_chess_game")
    chess_robot = Chessrobot()
    chess_robot.display_image("WZL_logo.png")
    chess_robot.init_gripper()
    chess_robot.load_corner_coordinates("table_corner_preset.yml")
    chess_robot.go_to_waiting_position()

    #notification.notify(title="RoboChess", message="initialising board... do not block camera", timeout=2)
    chess_robot.display_image("robotturn.png")
    # Make Perception instance
    percept = CvPerception()
    percept.make_board("calibrate//emptyBoard.jpeg")

    attempts = 3
    game_state_current = None
    while game_state_current is None and attempts>0:
        try:
            print("attempts left: ", attempts)
            attempts = attempts-1
            board_img_current = acquire_image_hq()  # cv.imread("test_images//chessTest3.jpeg")
            game_state_current = percept.update_board(board_img_current)
        except ValueError:
            pass
    #print("")
    #print(game_state_current)
    #game_state_curr = "8/8/4k1p1/8/1B6/4K2R/8/18"
    #print("")
    #print(game_state_curr)
    chess_vis(game_state_current)
    chess_robot.display_image("current_board.png")
    #notification.notify(title="RoboChess", message="Please make a move and press WHEEL button", timeout=2)
    chess_robot.display_image("yourturn.png")
    chess_robot.wait_for_turn()


    #i = 1
    try:
        while keep_playing: #press enter to break
            #TODO clean exit while loop
            #notification.notify(title="RoboChess", message="Robot's turn, do not block camera!", timeout=2)
            chess_robot.display_image("robotturn.png")

            game_state_prev = game_state_current

            #TODO attempt again (3 times) if acquired image is invalid (e.g. not all 64 squares are seen)
            attempts = 3
            robot_chess_move = None
            while robot_chess_move is None and attempts > 0:
                try:
                    print("attempts left: ", attempts)
                    attempts = attempts-1
                    board_img_current = acquire_image_hq()  # cv.imread("test_images//chessTest3.jpeg")
                    game_state_curr = percept.update_board(board_img_current)
                    robot_chess_move, is_capture, game_state_new = create_chess_move_and_vis(game_state_curr,
                                                                                             game_state_prev,
                                                                                             'b')
                except:
                    pass
            #print("")
            #print(game_state_curr)
            #game_state_curr = "8/8/4k1p1/8/1B6/4K1R1/8/8"
            #print("")
            #print(game_state_curr)

            #robot_chess_move, is_capture, game_state_new = create_chess_move_and_vis(game_state_curr, game_state_prev,
            #                                                                         'b')  # the robot plays this color
            chess_robot.display_image("current_board.png")

            print(robot_chess_move)
            letter_start, number_start, letter_end, number_end = robot_chess_move
            if is_capture:
                chess_robot.remove_chess_piece(letter_end.upper(), 9 - int(number_end))

            chess_robot.move_chess_piece(letter_start.upper(), 9-int(number_start), letter_end.upper(), 9-int(number_end))

            chess_vis(game_state_new, last_move=robot_chess_move)
            chess_robot.go_to_waiting_position()
            chess_robot.display_image("current_board.png")

            #notification.notify(title="RoboChess", message="Please make a move and press WHEEL button", timeout=2)
            chess_robot.display_image("yourturn.png")

            if not keep_playing:
                break
            try:
                chess_robot.wait_for_turn()
            except KeyboardInterrupt:
                break
            #i = i + 1
        print("finished without error")
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()
