"""
Autor: team_omd
"""
import easyocr
import cv2 as cv
import matplotlib.pyplot as plt

img_raw = cv.imread('test_images/K.jpg')
img_raw = cv.Canny(img_raw, 10, 100)

cv.imshow("img", img_raw)

# toDo: convert to binary
# toDo: erode and dilate
cv.waitKey()

# this needs to run only once to load the model into memory
reader = easyocr.Reader(['en'])
i = 0
result = []
while result == [] and i < 100:
    i += 1
    # grab the dimensions of the image and calculate the center of the image
    (h, w) = img_raw.shape[:2]
    (cX, cY) = (w // 2, h // 2)
    # rotate our image by 45 degrees around the center of the image
    M = cv.getRotationMatrix2D((cX, cY), 365.0/100.0*i, 1.0)
    img = cv.warpAffine(img_raw, M, (w, h))
    result = reader.readtext(img, detail=1)
    print("result = " + result)

print(result)
for (coord, text, prob) in result:
    topleft, topright, bottomright, bottomleft = coord
    tx, ty = (int(topleft[0]), int(topleft[1]))
    bx, by = (int(bottomright[0]), int(bottomright[1]))
    cv.rectangle(img, (tx, ty), (bx, by), (0, 0, 255), 2)

cv.imshow("img", img)
cv.waitKey()

