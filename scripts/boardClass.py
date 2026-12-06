"""
original Autor:
https://de3-rob1-chess.readthedocs.io/en/latest/
modified by: team_omd
only for internal use
"""
import cv2 as cv
import numpy as np
from letter_recognition_lib import fit_circle
from predict_piece import predict_piece_from_cv_img


class Board:
    """
    Holds all the Square instances and the BWE matrix.
    """
    def __init__(self, squares, bwe=None):
        # Squares
        if bwe is None:
            bwe = []
        self.squares = squares
        # BWE Matrix
        self.bwe = bwe
        self.fen = ''

    def init_bwe(self):
        """
        Assigns initial setup states to squares and initialises the BWE matrix.
        """
        for i in range(8):
            self.squares[8*i + 0].state = 'E'
            self.squares[8*i + 1].state = 'E'
            self.squares[8*i + 2].state = 'E'
            self.squares[8*i + 3].state = 'E'
            self.squares[8*i + 4].state = 'E'
            self.squares[8*i + 5].state = 'E'
            self.squares[8*i + 6].state = 'E'
            self.squares[8*i + 7].state = 'E'

        bwe_matrix = []
        for square in self.squares:
            bwe_matrix.append(square.state)
        self.bwe = bwe_matrix

    def detect_chang_n_update_bwe(self, previous, current, predictor):
        current_bwe = []
        current_canny = cv.Canny(current, 100, 300)
        for i in range(0, len(self.squares)):
            i_square = self.squares[i]
            current_roi_bgr = i_square.calc_roi_color(current, boarder_filter=0)
            previous_roi_bgr = i_square.calc_roi_color(previous, debug=False)
            current_contur_area = i_square.calc_contour_len(current_canny)
            current_contour_ratio = int(current_contur_area / i_square.area * 100)
            empty_roi_bgr = i_square.emptyColor
            current_roi_gray = cv.cvtColor(np.array(current_roi_bgr, dtype='uint8').reshape((1, 1, 3)),
                                           cv.COLOR_RGB2GRAY)[0, 0]
            previous_roi_grayscale = cv.cvtColor(np.array(previous_roi_bgr, dtype='uint8').reshape((1, 1, 3)),
                                                 cv.COLOR_RGB2GRAY)
            empty_roi_gray = cv.cvtColor(np.array(empty_roi_bgr, dtype='uint8').reshape((1, 1, 3)),
                                         cv.COLOR_RGB2GRAY)[0, 0]
            current_contrast = i_square.calc_contrast(current)

            if (int(i/8)+i) % 2 == 0:  # the square is white
                if np.abs(int(empty_roi_gray)-int(current_roi_gray)) < 50 \
                        and current_contrast < 20 \
                        and current_contour_ratio < 1 \
                        and not current_contur_area:
                    current_bwe.append('E')  # the square is empty
                    self.squares[i].state = 'E'
                else:
                    #detected_fig, col = i_square.detect_letter(current)
                    detected_fig, col, detect_letter_de = predict_piece_from_cv_img(predictor, i_square.crop_square_img(current))
                    self.squares[i].state = detected_fig
                    current_bwe.append(col)
                    # if current_roi_grayscale > 256 * 1 / 6:
                    #     current_bwe.append('W')
                    # else:
                    #     current_bwe.append('B')
            else:  # the square is black
                if np.abs(int(empty_roi_gray)-int(current_roi_gray)) < 50 \
                        and current_contrast < 20 \
                        and current_contour_ratio < 1 \
                        and not current_contur_area:
                    # current_roi_gray < 256 * 1/5:  # or current_contrast < 2:
                    current_bwe.append('E')
                    self.squares[i].state = 'E'
                else:
                    #detected_fig, col = i_square.detect_letter(current)
                    detected_fig, col, detect_letter_de = predict_piece_from_cv_img(predictor, i_square.crop_square_img(current))
                    self.squares[i].state = detected_fig
                    current_bwe.append(col)
                    # if current_roi_grayscale < 256 * 1/6:
                    #     current_bwe.append('B')
                    # else:
                    #     current_bwe.append('W')

        self.bwe = current_bwe
        print(self.get_bwe())
        print("")
        print(self.get_fen_mat())
        self.fen = self.calc_fen_str()
        return self.fen

    def get_bwe(self):
        """
        Converts BWE from list of strings to a rotated numpy array
        """
        bwe = np.zeros((8, 8), dtype=np.int8)
        counter = 0
        bwe_matrix = self.bwe
        for i in range(8):
            for j in range(8):
                if bwe_matrix[counter] == 'E':
                    tmp = 0
                elif bwe_matrix[counter] == 'W':
                    tmp = 1
                elif bwe_matrix[counter] == 'B':
                    tmp = 2
                bwe[i][j] = tmp
                counter += 1
        return bwe

    def get_fen_mat(self):
        """
        """
        fen_mat = np.empty((8, 8), dtype=np.str)
        counter = 0
        for i in range(8):
            for j in range(8):
                iSquare = self.squares[counter]
                fen_mat[i][j] = iSquare.state
                counter += 1
        # Rotation in return statement
        return fen_mat

    def calc_fen_str(self):
        fen = ''
        eCount = 0
        for ind, iSquare in enumerate(self.squares):
            iState = iSquare.state
            if iState == 'E':
                eCount += 1
                if (ind + 1) % 8 == 0:
                    fen += str(eCount)
                    eCount = 0
            else:
                if eCount != 0:
                    fen += str(eCount)
                    eCount = 0
                fen += iState

            if ind % 8 == 0 and 0 < ind < 63:
                fen += '/'
        return fen