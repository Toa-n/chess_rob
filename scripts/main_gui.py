# This file contains a GUI for the ChessBot
from PyQt5.QtGui import QPixmap, QColor
from PyQt5.QtWidgets import (
    QLabel,
    QWidget,
    QApplication,
    QGridLayout,
    QVBoxLayout,
    QHBoxLayout,
    QGraphicsDropShadowEffect)
from PyQt5 import QtCore
import time


def get_sized_image(path: str, width, height):
    """
    Returns a QPixmap cropped and resized to a specified size (similar to KeepAspectRatioByExpanding but centered)
    :param path: Location of the image
    :param width: width in px
    :param height: height in px
    :return: QPixMap
    """
    pixmap = QPixmap(path)
    size = [pixmap.size().width(), pixmap.size().height()]
    if size[0] / size[1] > width / height:  # image too wide
        rect = [int(size[0] // 2 - (size[1] * width / height) // 2), 0, size[1] * width // height, size[1]]
    else:  # image too high
        rect = [0, int(size[1] // 2 - (size[0] * height / width) // 2), size[0], size[0] * height // width]

    pixmap = pixmap.copy(*rect)

    return pixmap.scaled(width, height)


def shadow(size: int):
    """
    Gives a shadow object for giving widgets a shadow
    :param size: Blur size
    :return: QGraphicsDropShadowEffect object
    """
    shadow = QGraphicsDropShadowEffect()
    shadow.setBlurRadius(size)
    shadow.setColor(QColor(27, 53, 75, 100))
    # shadow.setColor(QColor(0, 0, 0))
    shadow.setXOffset(0)
    shadow.setYOffset(2)
    return shadow


class Card(QLabel):
    def __init__(self, image, title, subtitle=None, height=70, image_size=60, border_radius=0, font_size=18):
        super().__init__()
        self.setStyleSheet(f"""QLabel {{background-color: #FCFCFC;
                                        border-radius: {border_radius};
                                        padding: 0px;
                                        margin: 0px;}}""")
        grid_layout = QGridLayout()
        grid_layout.setContentsMargins(5, 0, 0, 0)
        self.setFixedHeight(height)
        self.setLayout(grid_layout)
        self.setGraphicsEffect(shadow(8))
        # region image label
        label = QLabel()
        label.setStyleSheet(f"""QLabel {{border-radius: {image_size // 2 - 6}px;
                                         background-color: #FFFFFF;
                                         padding: 5px;
                                         margin: 5px;}}""")
        image = get_sized_image(image, image_size - 20, image_size - 20)
        label.setPixmap(image)
        label.setGraphicsEffect(shadow(20))
        label.setFixedHeight(image_size)
        label.setFixedWidth(image_size)
        grid_layout.addWidget(label, 1, 0, 2, 1)
        # endregion
        # region text
        label = QLabel(title)
        label.setFixedHeight(int(font_size * 1.3))
        # label.setAlignment(QtCore.Qt.AlignCenter)
        label.setStyleSheet(f"""QLabel {{color: #DD000000;
                                         font-size: {font_size}px;
                                         padding: 0px;
                                         margin: 0px;}}""")
        if subtitle is None:
            grid_layout.addWidget(label, 1, 2, 2, 1)
        else:
            grid_layout.addWidget(label, 1, 2)

            # creating subtitle
            label = QLabel(subtitle)
            label.setFixedHeight(16)
            # label.setAlignment(QtCore.Qt.AlignCenter)
            label.setStyleSheet(f"""QLabel {{color: #CC000000;
                                             font-size: 16px;
                                             padding: 0px;
                                             margin: 0px;}}""")
            grid_layout.addWidget(label, 2, 2)
        grid_layout.setColumnStretch(1, 1)
        grid_layout.setColumnStretch(3, 2)
        grid_layout.setRowStretch(0, 1)
        grid_layout.setRowStretch(3, 1)
        # endregion


class TimerWidget(QLabel):
    def __init__(self, image, name, time_str):
        super().__init__()
        self.setStyleSheet("""QLabel {background: #F9F9F9;
                                      border-radius: 16px;
                                      padding: 8px;}""")
        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(self.layout)
        self.player_card = Card(image, name, border_radius=8, font_size=24)
        self.time_label = QLabel(time_str)
        self.time_label.setStyleSheet("""QLabel {font-size: 40px;
                                                 color: #CC000000;}""")
        self.time_label.setFixedHeight(80)
        self.setFixedHeight(200)
        self.setFixedWidth(400)
        self.time_label.setAlignment(QtCore.Qt.AlignCenter)
        self.layout.addWidget(self.player_card)
        self.layout.addStretch()
        self.layout.addWidget(self.time_label)
        self.layout.addStretch()
        self.setGraphicsEffect(shadow(12))

    def update_time(self, time_str: str):
        self.time_label.setText(time_str)


class Gui(QWidget):
    def __init__(self):
        application = QApplication([])

        # region define Frames
        super().__init__()
        self.setStyleSheet("""QWidget {padding: 0px;
                                       margin: 0px;}""")

        self.top_bar = QWidget()
        self.top_bar.setStyleSheet("""QWidget {background-color: #FFFFFF;
                                               margin: 0px; 
                                               padding: 0px;
                                               height: 200px;}""")
        self.top_bar.setGraphicsEffect(shadow(50))

        self.info_frame = QWidget()
        self.info_frame.setStyleSheet("""QWidget {padding: 0px;
                                                  border-radius: 20px;}""")
        # endregion

        self.vertical_layout = QVBoxLayout()
        self.vertical_layout.setContentsMargins(0, 0, 0, 0)
        self.vertical_layout.addWidget(self.top_bar)
        self.vertical_layout.addStretch(1)

        self.setLayout(self.vertical_layout)
        self.setGeometry(0, 0, 350, 400)
        self.setWindowTitle('RoboChess')

        # region title bar
        self.top_bar_layout = QHBoxLayout(self.top_bar)
        # Title
        self.top_bar_layout.addStretch(1)
        label = QLabel(text="RoboChess")
        label.setStyleSheet("""QLabel {font-size: 40px;
                                       margin: 30px;}""")
        self.top_bar_layout.addWidget(label)
        self.top_bar_layout.addStretch(17)

        # Logo
        label = QLabel()
        pixmap = QPixmap('WZL-Logo.png')
        label.setPixmap(pixmap)
        self.top_bar_layout.addWidget(label)
        # endregion

        self.main_layout = QHBoxLayout()
        self.main_layout.setContentsMargins(10, 10, 10, 10)

        self.vertical_layout.addLayout(self.main_layout, stretch=20)
        self.vertical_layout.addStretch(1)
        self.board_layout = QGridLayout()
        self.image_layout = QVBoxLayout()
        self.main_layout.addStretch(1)
        self.main_layout.addLayout(self.board_layout)
        self.main_layout.addStretch(2)

        # region Images
        # Card around images
        self.image_widget = QWidget()
        self.image_widget.setStyleSheet("""QWidget{background: #F9F9F9;
                                                   border-radius: 16;
                                                   padding:4}""")
        self.image_widget.setGraphicsEffect(shadow(20))
        self.image_widget.setLayout(self.image_layout)

        # first heading
        label = QLabel("Kamerabild")
        label.setStyleSheet("""QLabel {padding: 0px;
                                       border-radius: 0px;
                                       font-size: 20px}""")
        label.setAlignment(QtCore.Qt.AlignCenter)
        self.image_layout.addWidget(label)

        # first image
        self.raw_image_label = QLabel()
        self.raw_image_label.setScaledContents(True)
        self.raw_image_label.setStyleSheet("""QLabel {padding:0px;
                                                      border-radius: 0px;}""")
        self.raw_image_label.setGraphicsEffect(shadow(12))
        self.image_layout.addWidget(self.raw_image_label)

        # second heading
        self.image_layout.addStretch(1)
        label = QLabel("Verarbeitetes Bild")
        label.setStyleSheet("""QLabel {padding: 0px;
                                       border-radius: 0px;
                                       font-size: 20px}""")
        label.setAlignment(QtCore.Qt.AlignCenter)
        self.image_layout.addWidget(label)

        # second image
        self.processed_image_label = QLabel()
        self.processed_image_label.setScaledContents(True)
        self.processed_image_label.setStyleSheet("""QLabel {padding:0px;
                                                            border-radius: 0px;}""")
        self.processed_image_label.setGraphicsEffect(shadow(12))
        self.image_layout.addWidget(self.processed_image_label)

        self.main_layout.addWidget(self.image_widget)
        self.main_layout.addStretch(1)
        # endregion

        # region chessboard
        # Board
        self.chessboard_label = QLabel()
        self.chessboard_label.setScaledContents(True)
        self.chessboard_label.setGraphicsEffect(shadow(20))
        self.chessboard_label.setStyleSheet("""QLabel {border-radius: 16px;
                                                       background-color: #212121;
                                                       padding: 10px;}""")
        self.board_layout.addWidget(self.chessboard_label, 1, 0, 5, 1)

        # Players and timers
        self.black_timer = TimerWidget("Pieces/black_king.png", "Cobotsen, Magnus", "2:12")
        self.board_layout.addWidget(self.black_timer, 2, 1)
        self.white_timer = TimerWidget("Pieces/king.png", "Spieler", "0:00")
        self.board_layout.addWidget(self.white_timer, 4, 1)
        # endregion

        # region pieces
        self.pieces_widget = QWidget()
        self.pieces_widget.setStyleSheet("""QWidget {background: #F9F9F9;
                                                    border-radius: 16;
                                                    padding:8;}""")
        self.pieces_widget.setGraphicsEffect(shadow(20))
        self.pieces_layout = QGridLayout(self.pieces_widget)
        label = Card("Pieces/king.png", "König/King", border_radius=8)
        self.pieces_layout.addWidget(label, 0, 0)
        label = Card("Pieces/queen.png", "Dame/Queen", border_radius=8)
        self.pieces_layout.addWidget(label, 0, 1)
        label = Card("Pieces/rook.png", "Turm/Rook", border_radius=8)
        self.pieces_layout.addWidget(label, 0, 2)
        label = Card("Pieces/bishop.png", "Priester/Bishop", border_radius=8)
        self.pieces_layout.addWidget(label, 1, 0)
        label = Card("Pieces/knight.png", "Ritter/Knight", border_radius=8)
        self.pieces_layout.addWidget(label, 1, 1)
        label = Card("Pieces/pawn.png", "Bauer/Pawn", border_radius=8)
        self.pieces_layout.addWidget(label, 1, 2)
        self.board_layout.addWidget(self.pieces_widget, 7, 0)
        # endregion
        # self.board_layout.setRowStretch(0, 1)
        self.board_layout.setRowStretch(6, 1)
        # self.board_layout.setRowStretch(8, 1)
        self.board_layout.setColumnStretch(2, 1)

        self.update_images()
        self.show()
        self.starttime = time.time()
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update)
        self.timer.start(2000)
        application.exec()

    def update_images(self):
        """
        Updates the images of the processing steps
        :return: None
        """
        # raw image
        pixmap = get_sized_image('debug//11_current_bgr_img.jpeg', 370, 370)
        self.raw_image_label.setPixmap(pixmap)

        # processed image
        pixmap = get_sized_image('debug//13_current_crop_chess.jpeg', 370, 370)
        self.processed_image_label.setPixmap(pixmap)

        # chessboard
        pixmap = get_sized_image('current_board.png', 650, 650)
        self.chessboard_label.setPixmap(pixmap)

    def update(self):
        self.update_images()
        time_white = time.time() - self.starttime
        time_white = time.strftime(f"{int(time_white // 60)}:{int(time_white % 60):02d}")
        self.white_timer.update_time(time_white)
        self.timer.start(1000)


if __name__ == '__main__':
    _ = Gui()
