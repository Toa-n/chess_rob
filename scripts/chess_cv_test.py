"""
Autor: team_omd
"""
import cv2 as cv
from perceptionClass import CvPerception
from cam_oak_d_pro_lib import acquire_image_hq


def detect_game_state():
    # get a picture of emptyBoardImg chessboard
    empyBoardImgPath = "calibrate//emptyBoard.jpeg"

    # Make Perception instance
    percept = CvPerception()
    percept.make_board(empyBoardImgPath)
    # percept.update_board(emptyBoardImg)

    # currentBoardImg = cv.imread(currentBoardImage)
    currentBoardImg = acquire_image_hq()  # cv.imread("test_images//chessTest3.jpeg")
    fen = percept.update_board(currentBoardImg)
    return fen


if __name__ == "__main__":
    fen = detect_game_state()