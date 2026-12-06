"""
Tool for detecting an aruco marker with OAK-D Pro camera
Autor: team_omd
2023.04.05
"""
import cv2  # pip install opencv-contrib-python==4.7.0.72
from cv2 import aruco

import depthai as dai  # pip install depthai==2.20.2.0

if __name__ == "__main__":
    """
    code for marker"""
    # Initialize aruco parameters
    arucoDict = cv2.aruco.Dictionary_get(cv2.aruco.DICT_4X4_50)
    arucoParams = cv2.aruco.DetectorParameters_create()

    """
    code for camera"""
    # Create pipeline
    pipeline = dai.Pipeline()
    # Define sources and outputs
    monoLeft = pipeline.create(dai.node.MonoCamera)
    xoutLeft = pipeline.create(dai.node.XLinkOut)
    xoutLeft.setStreamName('left')
    # Properties
    monoLeft.setBoardSocket(dai.CameraBoardSocket.LEFT)
    monoLeft.setResolution(dai.MonoCameraProperties.SensorResolution.THE_720_P)
    # Linking
    monoLeft.out.link(xoutLeft.input)

    # Connect to device and start pipeline
    with dai.Device(pipeline) as device:
        # Output queues will be used to get the grayscale frames from the outputs defined above
        qLeft = device.getOutputQueue(name="left", maxSize=4, blocking=False)

        while True:
            # Instead of get (blocking), we use tryGet (non-blocking) which will return the available data or None
            inLeft = qLeft.tryGet()

            if inLeft is not None:
                img = inLeft.getCvFrame()
                (corners, ids, rejected) = cv2.aruco.detectMarkers(img, arucoDict, parameters=arucoParams)
                frame_markers = aruco.drawDetectedMarkers(img.copy(), corners, ids)
                cv2.imshow('detection', frame_markers)
                if ids is not None:
                    print("marker was detected")

            if cv2.waitKey(1) == ord('q'):
                break
