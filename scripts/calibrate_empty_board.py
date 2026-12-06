from cam_oak_d_pro_lib import acquire_image_hq
import cv2 as cv

currentBoardImg = acquire_image_hq()
cv.imwrite("calibrate//emptyBoard.jpeg", currentBoardImg)

