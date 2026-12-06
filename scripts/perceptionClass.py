"""
original Autor:
https://de3-rob1-chess.readthedocs.io/en/latest/
modified by: team_omd
only for internal use
"""
from chess_cv_lib import *
import cv2 as cv
from boardClass import Board
from predict_piece import Predictor


class CvPerception:
    def __init__(self, board=0, previous=0, predictor_model_path="model.h5"):
        # The Board instance
        self.board = board
        self.chessboard_boundary_points = None
        # The previous image
        self.previous = previous
        predictor = Predictor(predictor_model_path)
        self.predictor = predictor

    def make_board(self, empty_board_img_path):
        empty_board_img = cv.imread(empty_board_img_path)
        square_image, corners, chessboard_boundary_points = process_image(empty_board_img, initial=True)

        # Get list of Square class instances
        squares = makeSquares(corners, square_image.copy(), debug=True)

        # Make a Board class from all the squares to hold information
        self.board = Board(squares)
        self.board.init_bwe()
        self.chessboard_boundary_points = chessboard_boundary_points
        self.previous = square_image

        print("")
        print("The initial BWE has been assigned as: ")
        bwe_matrix = self.board.get_bwe()
        print("")
        print(bwe_matrix)
        print("")

    def update_board(self, current_board_raw):
        current_square_img, _, _ = process_image(current_board_raw, initial=False,
                                                 largest_contour_points=self.chessboard_boundary_points)
        init_img = copy.deepcopy(self.previous)
        current_square_img = cv.resize(current_square_img, (init_img.shape[0], init_img.shape[1]))

        fen = self.board.detect_chang_n_update_bwe(init_img, current_square_img, self.predictor)
        return fen
