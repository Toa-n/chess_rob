"""
original Autor:
https://de3-rob1-chess.readthedocs.io/en/latest/
modified by: team_omd
only for internal use
"""
import cv2 as cv
#import imutils
import numpy as np
#from skimage.metrics import structural_similarity
from squareClass import Square
import depthai as dai  # pip install depthai==2.20.2.0
import copy


def acquire_image_():
    # Create pipeline
    pipeline = dai.Pipeline()
    # Define sources and outputs
    cam_rgb = pipeline.create(dai.node.ColorCamera)
    # cam_rgb.setIspScale(1, 3)
    cam_rgb.setPreviewSize(600, 600)
    # cam_rgb.setInterleaved(False)

    # XLinkOut is a "way out" from the device. Any data you want to transfer to host need to be sent via XLink
    xout_rgb = pipeline.createXLinkOut()
    xout_rgb.setStreamName("rgb")
    cam_rgb.video.link(xout_rgb.input)

    # Properties
    # monoLeft.setBoardSocket(dai.CameraBoardSocket.LEFT)
    # monoLeft.setResolution(dai.MonoCameraProperties.SensorResolution.THE_720_P)
    # Linking
    # monoLeft.out.link(xoutLeft.input)

    # Connect to device and start pipeline
    with dai.Device(pipeline) as device:
        # Output queues will be used to get the grayscale frames from the outputs defined above
        # qLeft = device.getOutputQueue(name="left", maxSize=4, blocking=False)
        q_rgb = device.getOutputQueue("rgb")
        i = 0
        while True:
            # Instead of get (blocking), we use tryGet (non-blocking) which will return the available data or None
            in_rgb = q_rgb.tryGet()
            if in_rgb is not None:
                img = in_rgb.getCvFrame()
                i = i + 1
                if i >= 100:
                    break
    return img

def find_chess_board_corners(img, n_p_x=0, n_p_y=0):
    ret = False
    corners_fine = None
    n_points_min = 5
    n_points_max = 10
    ret_arr = np.full((n_points_max-n_points_min, n_points_max-n_points_min), False)
    n_corners = np.full((n_points_max - n_points_min, n_points_max - n_points_min), 0)

    for n_points_x in range(n_points_min, n_points_max):
        for n_points_y in range(n_points_min, n_points_max):
            # Find the chess board corners
            ret, _ = cv.findChessboardCorners(img, (n_points_x, n_points_y), None)
            ret_arr[n_points_x - n_points_min, n_points_y - n_points_min] = ret
            if ret:
                n_corners[n_points_x-n_points_min, n_points_y-n_points_min] = n_points_x + n_points_y

    if np.any(ret_arr):
        (i, j) = np.unravel_index(n_corners.argmax(), n_corners.shape)
        n_p_x = i + n_points_min
        n_p_y = j + n_points_min
        ret, corners = cv.findChessboardCorners(img, (n_p_x, n_p_y), None)
        gray = cv.cvtColor(img, cv.COLOR_BGR2GRAY)
        # termination criteria
        criteria = (cv.TERM_CRITERIA_EPS + cv.TERM_CRITERIA_MAX_ITER, 30, 0.001)
        corners_fine = cv.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)
        # Draw and display the corners
        # cv.drawChessboardCorners(img, (n_p_x, n_p_y), corners_fine, ret)
        # cv.imshow('img', img)
        # cv.waitKey()

    return ret, corners_fine, n_p_x, n_p_y


def process_image(img_in, initial=False, largest_contour_points=None, res=(400, 400), all_corners=None):
    img = copy.deepcopy(img_in)
    img_blur, adaptive_thresh = preprocess_image(img)
    # res, corners, n_points_x, n_points_y = find_chess_board_corners(img_blur)
    if initial:
        cv.imwrite("debug//01_initial_adaptive_thresh.jpeg", adaptive_thresh)
        # Extract chessboard from img_blur
        chessboard_image, board_contour_image, largest_contour_points = image_analysis(img_blur, adaptive_thresh)
        cv.imwrite("debug//02_initial_board_contour_image.jpeg", board_contour_image)
        cv.imwrite("debug//03_initial_chessboard_image.jpeg", chessboard_image)
    else:
        cv.imwrite("debug//11_current_bgr_img.jpeg", img)
        cv.imwrite("debug//12_current_adaptive_thresh.jpeg", adaptive_thresh)

    image_warp = img_blur.copy()
    image_warp, _ = four_point_transform(image_warp, largest_contour_points)
    crop_chess = crop_image_boarder(image_warp, 4)
    final_img = crop_chess #cv.resize(crop_chess, res)
    if initial:
        cv.imwrite("debug//04_initial_crop_chess.jpeg", crop_chess)
        # Canny edge detection - find key outlines
        canny_image = cv.Canny(final_img, 100, 300)
        cv.imwrite("debug//05_initial_canny_contours.jpeg", canny_image)
        # Hough line detection to find rho & theta of any lines
        horizontal_lines, vertical_lines, hough_lines_image = hough_lines(canny_image, final_img)
        cv.imwrite("debug//06_hough_lines_image.jpeg", hough_lines_image)
        # Find intersection points from Hough lines and filter them
        intersections, intersections_img = findIntersections(horizontal_lines, vertical_lines, final_img)
        cv.imwrite("debug//07_initial_intersections_found.jpeg", intersections_img)
        # Assign intersections to a sorted list of lists
        all_corners, corner_img = assignIntersections(final_img, intersections, debug=True)
        cv.imwrite("debug//08_initial_final_corners.jpeg", intersections_img)
    else:
        cv.imwrite("debug//13_current_crop_chess.jpeg", crop_chess)
    return final_img, all_corners, largest_contour_points


def corner_harris(image_in):
    image_out = image_in.copy()
    corners_out = np.zeros(image_out.shape)
    gray = cv.cvtColor(image_out, cv.COLOR_BGR2GRAY)
    gray = np.float32(gray)
    dst = cv.cornerHarris(gray, 2, 3, 0.04)
    dst = cv.dilate(dst, None)
    # Threshold for an optimal value, it may vary depending on the image.
    image_out[dst > 0.01 * dst.max()] = [0, 0, 255]
    corners_out[dst > 0.01 * dst.max()] = [255, 255, 255]
    get_cords_out = np.where(corners_out[:, :, 2] == 255)
    get_cords_out = np.array(get_cords_out)
    get_cords_out[[0, 1]] = get_cords_out[[1, 0]]
    return get_cords_out, image_out, corners_out


def preprocess_image(img_in, debug=False):
    """
    Converts input image to grayscale & applies adaptive thresholding.
    """
    img = copy.deepcopy(img_in)
    img = cv.GaussianBlur(img, (7, 7), 0)
    gray = cv.cvtColor(img, cv.COLOR_RGB2GRAY)
    # Show adaptively threshold image
    adaptive_thresh = cv.adaptiveThreshold(gray, 255, cv.ADAPTIVE_THRESH_GAUSSIAN_C, cv.THRESH_BINARY, 301, 1)
    return img, adaptive_thresh


def image_analysis(orig_img_in, processed_image_in):
    """
    Finds the contours in the chessboard, filters the largest_contour one (the chessboard) and masks it.
    """
    # Find contours and the largest contours
    contours, hierarchy = cv.findContours(processed_image_in, cv.RETR_TREE, cv.CHAIN_APPROX_SIMPLE)
    img_contours = orig_img_in.copy()
    for c in range(len(contours)):
        area = cv.contourArea(contours[c])
        perimeter = cv.arcLength(contours[c], True)
        # Filtering the chessboard edge / Error handling as some contours are so small to give zero division
        # For test values are 70-40, for Board values are 80 - 75 - will need to recalibrate if change
        # the largest_contour square is always the largest_contour ratio
        if c == 0:
            largest_ratio = 0
        if perimeter > 0:
            ratio = area / perimeter
            if ratio > largest_ratio:
                largest_contour = contours[c]
                largest_ratio = ratio
                lperimeter = perimeter
                larea = area
        else:
            pass
    # Epsilon parameter needed to fit contour to polygon
    epsilon = 0.1 * lperimeter
    # Approximates a polygon from chessboard edge
    chessboard_edge = cv.approxPolyDP(largest_contour, epsilon, True)

    # DEBUG
    color = (0, 0, 255)
    cv.drawContours(img_contours, [chessboard_edge], -1, color, 2)

    # Create new all black image
    mask = np.zeros((orig_img_in.shape[0], orig_img_in.shape[1]), 'uint8') * 125
    # Copy the chessboard edges as a filled white polygon
    cv.fillConvexPoly(mask, chessboard_edge, 255, 1)
    # Assign all pixels to out that are white (i.e. the chessboard)
    extracted = np.zeros_like(orig_img_in)
    extracted[mask == 255] = orig_img_in[mask == 255]
    # Make mask green in order to facilitate removal of the red strip around chessboard
    extracted[np.where((extracted == [125, 125, 125]).all(axis=2))] = [0, 0, 20]
    # Adds same coloured line to remove red strip based on chessboard edge
    cv.polylines(extracted, [chessboard_edge], True, (0, 255, 0), thickness=5)

    """ warp the image"""
    largest_contour_points = largest_contour.reshape(-1, 2)
    largest_contour_points = np.array(largest_contour_points.T)
    return extracted, img_contours, largest_contour_points


def four_point_transform(image_in, points_in):
    """
    :param image_in:
    :param points_in:
    :return:
    """
    # obtain a consistent order of the points and unpack them individually
    # initialize a list of coordinates that will be ordered such that the first entry in the list is the top-left,
    # the second entry is the top-right, the third is the bottom-right, and the fourth is the bottom-left
    rect = np.zeros((4, 2), dtype="float32")
    # the top-left point will have the smallest sum, whereas the bottom-right point will have the largest sum
    s = points_in.sum(axis=0)
    rect[0] = points_in[:, np.argmin(s)]
    rect[2] = points_in[:, np.argmax(s)]
    # now, compute the difference between the points, the top-right point will have the smallest difference,
    # whereas the bottom-left will have the largest difference
    diff = np.diff(points_in, axis=0)
    rect[1] = points_in[:, np.argmin(diff)]
    rect[3] = points_in[:, np.argmax(diff)]
    (tl, tr, br, bl) = rect
    # compute the width of the new image, which will be the
    # maximum distance between bottom-right and bottom-left
    # x-coordinates or the top-right and top-left x-coordinates
    widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
    widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
    maxWidth = max(int(widthA), int(widthB))
    # compute the height of the new image, which will be the
    # maximum distance between the top-right and bottom-right
    # y-coordinates or the top-left and bottom-left y-coordinates
    heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
    heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
    maxHeight = max(int(heightA), int(heightB))

    # now that we have the dimensions of the new image, construct
    # the set of destination points to obtain a "birds eye view",
    # (i.e. top-down view) of the image, again specifying points
    # in the top-left, top-right, bottom-right, and bottom-left
    # order
    target_dim = min(maxHeight, maxWidth)
    target_dim = int(target_dim/2)
    dst = np.array([
        [0, 0],
        [target_dim - 1, 0],
        [target_dim - 1, target_dim - 1],
        [0, target_dim - 1]], dtype="float32")
    # compute the perspective transform matrix and then apply it
    M = cv.getPerspectiveTransform(rect, dst)
    warped = cv.warpPerspective(image_in, M, (target_dim, target_dim))
    # return the warped image
    return warped, dst


def hough_lines(edges, image):
    """
    Detects Hough lines
    """
    lines = cv.HoughLinesP(edges, rho=1, theta=1 * np.pi / 180, threshold=40, minLineLength=300, maxLineGap=200)
    N = lines.shape[0]
    # Draw lines on image
    New = []
    for i in range(N):
        x1 = lines[i][0][0]
        y1 = lines[i][0][1]
        x2 = lines[i][0][2]
        y2 = lines[i][0][3]
        New.append([x1,y1,x2,y2])
    lines = [Line(x1=New[i][0],y1= New[i][1], x2= New[i][2], y2=New[i][3]) for i in range(len(New))]
    # Categorise the lines into horizontal or vertical
    horizontal, vertical = categoriseLines(lines)
    # Filter out close lines based to achieve 9

    # STANDARD THRESHOLD SHOULD BE 20
    ver = filterClose(vertical, horizontal=False, threshold=20)
    hor = filterClose(horizontal, horizontal=True, threshold=20)

    debugImg = image.copy()
    drawLines(debugImg, ver)
    drawLines(debugImg, hor)
    return hor, ver, debugImg


def crop_image_boarder(img_in, perc):
    w1 = int(.01 * perc * img_in.shape[0])
    w2 = int(.01 * (100-perc) * img_in.shape[0])
    h1 = int(.01 * perc * img_in.shape[1])
    h2 = int(.01 * (100-perc) * img_in.shape[1])
    crop = img_in[h1:h2, w1:w2, :]
    border_size = 5
    crop = cv.copyMakeBorder(
        crop,
        top=border_size,
        bottom=border_size,
        left=border_size,
        right=border_size,
        borderType=cv.BORDER_CONSTANT,
        value=[0, 0, 255])
    return crop


def findIntersections(horizontals, verticals, image, debug=True):
    """
    Finds intersections between Hough lines and filters out close points. The filter relies on a computationally
    expensive for loop and could definitely be improved.
    """
    intersections = []

    # Finding the intersection points
    for horizontal in horizontals:
        for vertical in verticals:

            d = horizontal.dy*vertical.dx-horizontal.dx*vertical.dy
            dx = horizontal.c*vertical.dx-horizontal.dx*vertical.c
            dy = horizontal.dy*vertical.c-horizontal.c*vertical.dy

            if d != 0:
                x = abs(int(dx/d))
                y = abs(int(dy/d))
            else:
                return False

            intersections.append((x, y))
            #print(x,y)

    # Debug
    print("")
    print("We have found: " + str(len(intersections)) + " intersections.")
    print("")
    debugImg = image.copy()
    for intersection in intersections:
        cv.circle(debugImg, intersection, 10, 255, 1)


    ### FILTER

    # Filtering intersection points
    minDistance = 15

    # Only works if you run it several times -- WHY? Very inefficient
    # Now also works if run only once so comment the loop out
    for i in range(3):
        for intersection in intersections:
            for neighbor in intersections:
                distanceToNeighbour = np.sqrt((intersection[0] - neighbor[0]) ** 2 + (intersection[1] - neighbor[1]) ** 2)
                # Check that it's not comparing the same ones
                if distanceToNeighbour < minDistance and intersection != neighbor:
                    intersections.remove(neighbor)

    # We still have duplicates for some reason. We'll now remove these
    filteredIntersections = []
    # Duplicate removal
    seen = set()
    for intersection in intersections:
        # If value has not been encountered yet,
        # ... add it to both list and set.
        if intersection not in seen:
            filteredIntersections.append(intersection)
            seen.add(intersection)
    if debug:
        print("")
        print("We have filtered: " + str(len(filteredIntersections)) + " intersections.")
        print("")

    return filteredIntersections, debugImg


def assignIntersections(image, intersections, debug=True):
    """
    Takes the filtered intersections and assigns them to a list containing nine sorted lists, each one representing
    one row of sorted corners. The first list for instance contains the nine corners of the first row sorted
    in an ascending fashion. This function necessitates that the chessboard's horizontal lines are exactly
    horizontal on the camera image, for the purposes of row assignment.
    """

    # Corners array / Each list in list represents a row of corners
    corners = [[],[],[],[],[],[],[],[],[]]

    # Sort rows (ascending)
    intersections.sort(key=lambda x: x[1])

    # Assign rows first, afterward it's possible to swap them around within their rows for correct sequence
    row = 0
    rowAssignmentThreshold = 10

    for i in range(1, len(intersections)):
        if intersections[i][1] in range(intersections[i - 1][1] - rowAssignmentThreshold,
                                        intersections[i - 1][1] + rowAssignmentThreshold):
            corners[row].append(intersections[i - 1])
        else:
            corners[row].append(intersections[i - 1])
            row += 1
        # For last corner
        if i == len(intersections) - 1:
            corners[row].append(intersections[i])

    # Sort by x-coordinate within row to get correct sequence
    for row in corners:
        row.sort(key=lambda x: x[0])

    cornerCounter = 0
    debugImg = image.copy()
    for row in corners:
        for corner in row:
            cv.circle(debugImg, corner, 10, 255, 1)
            cornerCounter += 1

    print("")
    print("There are: " + str(cornerCounter) + " corners that were found.")
    print("")
    return corners, debugImg


class Line:
    def __init__(self, x1, y1, x2, y2):
        """
        Holds the lines gradient, two points and some other information.
        """
        self.x1 = x1
        self.y1 = y1
        self.x2 = x2
        self.y2 = y2

        self.dy = self.y2 - self.y1
        self.dx = self.x2 - self.x1
        self.centerH = (self.y1 + self.y2) / 2
        self.centerV = (self.x1 + self.x2) / 2
        self.center = (self.centerV, self.centerH)

        if abs(self.dx) > abs(self.dy):
            self.category = 'horizontal'
        else:
            self.category = 'vertical'

        self.c = -(self.x1 * self.y2 - self.x2 * self.y1)

    def draw(self, image, color=(0, 0, 255), thickness=2):
        """
        Draws line onto an image.
        """
        cv.line(image, (self.x1, self.y1), (self.x2, self.y2), color, thickness)

    def intersect(self, other):
        """
        Finds intersections points between two lines.
        """

        if self.x * other.b == other.a * self.y:
            raise ValueError("Lines have the same slope.")

        a = np.array ( ( (self.x, self.y), (other.a, other.b) ) )
        b = np.array ( (-self.c, -other.c) )
        x, y = np.linalg.solve(a,b)

        return x, y


def drawLines(image, lines, color=(0,0,255), thickness=2):
    for l in lines:
        l.draw(image, color, thickness)


def categoriseLines(lines, debug=False):
    """
    Sorts the lines into horizontal & Vertical. Then sorts the lines based on their respective centers
    (x for vertical, y for horizontal).
    """
    import operator
    horizontal = []
    vertical = []
    for i in range(len(lines)):
        if lines[i].category == 'horizontal':
            horizontal.append(lines[i])
        else:
            vertical.append(lines[i])

    #takes center of line & sorts
    if debug:
        print(horizontal)

    horizontal = sorted(horizontal, key=operator.attrgetter('centerH'))
    vertical = sorted(vertical, key=operator.attrgetter('centerV'))

    # sorted(horizontal, key=lambda l: l.getCenterH)
    #
    # horizontal = [(l.getCenter[1], l) for l in horizontal]
    # vertical = [(l.getCenter[0], l) for l in vertical]
    # print(horizontal)
    # # horizontal.sort()
    # # vertical.sort()
    #
    # horizontal = [l[1] for l in horizontal]
    # vertical = [l[1] for l in vertical]

    return horizontal,vertical


def filterClose(lines, horizontal=True, threshold = 40):
    """
    Filters close lines.
    """
    if horizontal:
        item = 1
    else:
        item = 0

    i = 0
    ret = []

    while i < len(lines):
        itmp = i
        while i < len(lines) and (lines[i].center[item] - lines[itmp].center[item] < threshold):
            i += 1
        ret.append(lines[itmp + int((i - itmp) / 2)])
    return ret


def makeSquares(corners, image, debug=True):
    """
    Instantiates the 64 squares given 81 corner points.
    """

    # List of Square objects
    squares = []
    coordinates = []
    # Lists containing positional and index information
    letters = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
    numbers = ['8', '7', '6', '5', '4', '3', '2', '1']
    index = 0

    for i in range(8):
        for j in range(8):
            # Make the square - yay!
            position = letters[j] + numbers[i]
            c1 = corners[i][j]
            c2 = corners[i][j+1]
            c3 = corners[i+1][j+1]
            c4 = corners[i+1][j]
            square = Square(position, c1, c2, c3, c4, index, image)
            squares.append(square)
            square.draw(image)
            index += 1
            #print(index)
            #xyz = square.getDepth(depthImage)
            #coordinates.append(xyz)
    #cv.imshow("Board Identified", image)

    if debug:
        cv.imwrite("debug//08_initial_squares.jpeg", image)
        print("Number of Squares found: " + str(len(squares)))

    return squares
