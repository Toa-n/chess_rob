"""
original Autor:
https://de3-rob1-chess.readthedocs.io/en/latest/
modified by: team_omd
only for internal use
"""
import cv2 as cv
import numpy as np
import pytesseract


class Square:
    """
    Class holding the position, index, corners, emptyBoardImg colour and state of a chess square
    """
    def __init__(self, position, c1, c2, c3, c4, index, image, state=''):
        # ID
        self.position = position
        self.index = index
        # Corners
        self.c1 = c1
        self.c2 = c2
        self.c3 = c3
        self.c4 = c4
        # State
        self.state = state

        # Actual polygon as a numpy array of corners
        self.contours = np.array([c1, c2, c3, c4], dtype=np.int32)

        # Properties of the contour
        self.area = cv.contourArea(self.contours)
        self.perimeter = cv.arcLength(self.contours, True)

        M = cv.moments(self.contours)
        cx = int(M['m10'] / M['m00'])
        cy = int(M['m01'] / M['m00'])

        # ROI is the small circle within the square on which we will do the averaging
        self.roi = (cx, cy)
        self.radius = int(.2*(self.area**.5))  # 5

        # Empty color. The colour the square has when it's not occupied, i.e. shade of black or white. By storing these
        # at the beginning of the game, we can then make much more robust predictions on how the state of the board has
        # changed.
        self.emptyColor = self.calc_roi_color(image, debug=False)

    def draw(self, image, color=(0, 0, 255), thickness=2):
        """
        Draws the square onto an image.
        """
        cv.drawContours(image, [self.contours], 0, color, thickness)
        # DEBUG
        cv.circle(image, self.roi, self.radius, (0, 0, 255), 1)

    def calc_roi_color(self, image, debug=True, boarder_filter=.08):
        """
        Finds the averaged color within the ROI within the square. The ROI is a circle with radius r from
        the centre of the square.
        """
        # Initialise mask
        #mask_image = np.zeros((image.shape[0], image.shape[1]), np.uint8)
        # Draw the ROI circle on the mask
        #cv.circle(mask_image, self.roi, self.radius * radius_factor, (255, 255, 255), -1)

        #rect = cv.boundingRect(mask_image)  # function that computes the rectangle of interest
        #cropped_img = image[rect[1]:(rect[1] + rect[3]), rect[0]:(rect[0] + rect[2])]

        cropped_img = self.crop_square_img(image, boarder_filter=boarder_filter)
        if debug:
            # cv.imshow("csi", cropped_img)
            cv.imwrite("debug//squares//roi_color//square_" + self.position + ".jpeg", cropped_img)
        # Find the average color
        average_raw = cv.mean(cropped_img)  # output has 4 channels, some are 0 depending on input

        # Need int format so reassign variable
        if len(image.shape) == 3:  # multiple channels
            average = (average_raw[:3])
            average_int = (int(average_raw[0]), int(average_raw[1]), int(average_raw[2]))
        elif len(image.shape) == 2:
            average_int = int(average_raw[0])
        # DEBUG
        # print(average)
        return average_int

    def calc_contrast(self, img, boarder_filter=.08):
        cropped_img = self.crop_square_img(img, boarder_filter=boarder_filter)
        cropped_img_gray = cv.cvtColor(cropped_img, cv.COLOR_BGR2GRAY)
        contrast = cropped_img_gray.std()
        return contrast

    def calc_contour_len(self, canny, debug=True, boarder_filter=.08):

        square_canny = self.crop_square_img(canny, boarder_filter=boarder_filter)
        contours, _ = cv.findContours(square_canny, cv.RETR_TREE, cv.CHAIN_APPROX_SIMPLE)
        area_max = 0
        for contour in contours:
            area = np.abs(cv.contourArea(contour))
            area_max = area+area_max

        if debug:
            cv.imwrite("debug//squares//canny//" + self.position + ".jpeg", square_canny)
            cv.imwrite("debug//squares//canny//chessboard_canny.jpeg", canny)
        return area_max

    def detect_letter(self, img, debug=True, boarder_filter=-.08):
        import letter_recognition_lib
        cropped_img = self.crop_square_img(img, boarder_filter=boarder_filter)

        res, col = letter_recognition_lib.detect_single_letter(cropped_img)
        if debug:
            cv.imwrite("debug//squares//" + self.position + ".jpeg", cropped_img)
        return res, col

    def crop_square_img(self, img, boarder_filter=0.0):
        i1 = max(self.c1[1], self.c2[1])
        i2 = min(self.c4[1], self.c3[1])
        delta_i = int((i2 - i1) * boarder_filter)
        j1 = max(self.c1[0], self.c4[0])
        j2 = min(self.c2[0], self.c3[0])
        delta_j = int((j2 - j1) * boarder_filter)
        cropped_img = img[i1 + delta_i:i2 - delta_i, j1 + delta_j:j2 - delta_j]
        return cropped_img
