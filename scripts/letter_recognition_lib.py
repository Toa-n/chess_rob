import cv2 as cv
import pytesseract


def detect_single_letter(img_in, debug=False):
    # Adding custom options
    gray = cv.cvtColor(img_in, cv.COLOR_BGR2GRAY)
    img_detect, col_gray = fit_circle(img_in, gray, debug=debug)
    custom_config = r'--oem 3 --psm 10 -c tessedit_char_whitelist=BPTRKD'

    i = 0
    result_raw = '\x0c'
    n_steps = 100.0
    while result_raw == '\x0c' and i < n_steps:
        i += 1
        # grab the dimensions of the image and calculate the center of the image
        (h, w) = img_detect.shape[:2]
        (cX, cY) = (w // 2, h // 2)
        # rotate our image by 45 degrees around the center of the image
        M = cv.getRotationMatrix2D((cX, cY), 365.0 / n_steps * i, 1.0)
        img = cv.warpAffine(img_detect, M, (w, h))
        result_raw = pytesseract.image_to_string(img, lang='eng', config=custom_config)
    print("result_out = " + result_raw)

    #
    if col_gray > 256/2:
        col = 'W'
        map_to = ['P', 'B', 'R', 'N', 'K', 'Q']
    else:
        col = 'B'
        map_to = ['p', 'b', 'r', 'n', 'k', 'q']

    map_from = ['B', 'P', 'T', 'R', 'K', 'D']

    if result_raw == '\x0c':
        result_out = 'E'
    else:
        ind = map_from.index(result_raw[0])
        result_out = map_to[ind]

    return result_out, col


def fit_circle(img_in, gray_in, debug=False):
    import numpy as np
    _, thresh = cv.threshold(gray_in, 0, 255, cv.THRESH_BINARY + cv.THRESH_OTSU)
    # thresh = cv.bitwise_not(thresh)

    element = cv.getStructuringElement(shape=cv.MORPH_RECT, ksize=(5, 5))

    morph_img = thresh.copy()
    cv.morphologyEx(src=thresh, op=cv.MORPH_CLOSE, kernel=element, dst=morph_img)
    canny = cv.Canny(img_in, 100, 300)
    contours, _ = cv.findContours(canny, cv.RETR_TREE, cv.CHAIN_APPROX_SIMPLE)
    radius = 0
    if contours:
        areas = [cv.contourArea(c) for c in contours]
        sorted_areas = np.sort(areas)
        cnt = contours[areas.index(sorted_areas[-1])]  # the biggest contour
        # r = cv.boundingRect(cnt)
        # cv.rectangle(img_in, (r[0], r[1]), (r[0] + r[2], r[1] + r[3]), (0, 0, 255), 2)

        # min circle (green)
        (x, y), radius = cv.minEnclosingCircle(cnt)
        center = (int(x), int(y))
        radius = int(radius*.9)
        if contours and 0 < radius < img_in.shape[0]/2:
            mask1 = np.zeros(img_in.shape[:2], dtype="uint8")
            mask2 = np.zeros(img_in.shape[:2], dtype="uint8")

            mask1 = cv.circle(mask1, center, radius, 255, -1)
            mask2 = cv.circle(mask2, center, np.int(radius*.9-1), 255, -1)

            mask3 = cv.subtract(mask1, mask2)

            masked_img = cv.bitwise_and(img_in, img_in, mask=mask1)
            col_img = cv.bitwise_and(img_in, img_in, mask=mask3)
            col = cv.mean(img_in, mask3)
            col_bgr = (int(col[0]), int(col[1]), int(col[2]))
            col_grayscale = cv.cvtColor(np.array(col_bgr, dtype='uint8').reshape((1, 1, 3)),
                                        cv.COLOR_RGB2GRAY)
        else:
            masked_img = img_in
            col = cv.mean(img_in)
            col_bgr = (int(col[0]), int(col[1]), int(col[2]))
            col_grayscale = cv.cvtColor(np.array(col_bgr, dtype='uint8').reshape((1, 1, 3)),
                                        cv.COLOR_RGB2GRAY)

    else:
        col_grayscale = -1
        masked_img = img_in
    if debug:
        cv.imwrite("debug//letter//gray_in.jpeg", gray_in)
        cv.imwrite("debug//letter//thresh2.jpeg", thresh)
        cv.imwrite("debug//letter//morph_img.jpeg", morph_img)
        cv.imwrite("debug//letter//canny.jpeg", canny)
        if contours and 0 < radius < img_in.shape[0]/2:
            cv.imwrite("debug//letter//mask1.jpeg", mask1)
            cv.imwrite("debug//letter//mask2.jpeg", mask2)
            cv.imwrite("debug//letter//mask3.jpeg", mask3)
            cv.imwrite("debug//letter//col_img.jpeg", col_img)
            cv.imwrite("debug//letter//masked_img.jpeg", masked_img)
    return masked_img, col_grayscale


if __name__ == "__main__":

    img_raw = cv.imread('train_data_labled//b//b_w_b.jpeg')
    result, col = detect_single_letter(img_raw, debug=True)


