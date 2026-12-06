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
    def __init__(self, image, title, subtitle=None, width=200, height=70, image_size=60, border_radius=0):
        super().__init__()
        self.setStyleSheet(f"""QLabel {{
                                        background-color: #F9F9F9;
                                        border-radius: {border_radius};
                                        width: {width};
                                        height: {height};
                                        padding: 0px;
                                        margin: 0px;
}}""")
        grid_layout = QGridLayout()
        self.setFixedHeight(height)
        self.setLayout(grid_layout)
        self.setGraphicsEffect(shadow(12))
        # region image label
        label = QLabel()
        label.setStyleSheet(f"""
                QLabel {{
                    border-radius: {image_size // 2 - 6}px;
                    background-color: #FFFFFF;
                    padding: 5px;
                    margin: 5px;
                    }}""")
        # label.setStyleSheet(f"""QLabel {{
        #                                     background-color: #FF0000
        #                                     width: {image_size};
        #                                     height: {image_size};
        #                                     border-radius: {image_size // 2-1}
        #                                     border-width: 4px;
        # }}""")
        image = get_sized_image(image, image_size - 20, image_size - 20)
        label.setPixmap(image)
        label.setGraphicsEffect(shadow(12))
        label.setFixedHeight(image_size)
        label.setFixedWidth(image_size)
        grid_layout.addWidget(label, 0, 0, 5, 1)
        # endregion
        # region text
        label = QLabel(title)
        label.setFixedHeight(20)
        # label.setAlignment(QtCore.Qt.AlignCenter)
        label.setStyleSheet(f"""QLabel {{
                                        color: #DD000000;
                                        font-size: 18px;
                                        padding: 0px;
                                        margin: 0px;
                                        }}""")
        if subtitle is None:
            grid_layout.addWidget(label, 0, 2, 5, 1)
        else:
            grid_layout.addWidget(label, 1, 2)

            # creating subtitle
            label = QLabel(subtitle)
            label.setFixedHeight(16)
            # label.setAlignment(QtCore.Qt.AlignCenter)
            label.setStyleSheet(f"""QLabel {{
                                            color: #CC000000;
                                            font-size: 16px;
                                            padding: 0px;
                                            margin: 0px;
                                            }}""")
            grid_layout.addWidget(label, 4, 2)
        grid_layout.setColumnStretch(1, 1)
        grid_layout.setColumnStretch(3, 2)
        grid_layout.setRowStretch(0, 1)
        grid_layout.setRowStretch(5, 2)
        # endregion


class TimerWidget(QWidget):
    def __init__(self, image, name, time):
        super().__init__()
        self.setStyleSheet("""QWidget{background: #F9F9F9;
                                      border-radius: 12;
                                      padding:4}""")
        self.layout = QVBoxLayout(self)
        self.player_card = Card(image, name, border_radius=8)
        self.time_label = QLabel(time)
        self.time_label.setStyleSheet("""QLabel {padding: 0px;
                                       border-radius: 0px;
                                       font-size: 40px}""")
        self.time_label.setFixedHeight(80)
        self.setFixedHeight(200)
        self.setFixedWidth(400)
        self.time_label.setAlignment(QtCore.Qt.AlignCenter)
        self.layout.addWidget(self.player_card)
        self.layout.addWidget(self.time_label)
        self.setGraphicsEffect(shadow(8))



class Gui(QWidget):
    def __init__(self):
        application = QApplication([])

        # region define Frames
        super().__init__()
        self.setStyleSheet("""
            QWidget {
                padding: 0px;
                margin: 0px;
            }""")

        self.top_bar = QWidget()
        self.top_bar.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                margin: 0px; 
                padding: 0px;
                height: 200px;
            }""")
        self.top_bar.setGraphicsEffect(shadow(50))

        main_frame = QWidget()
        main_frame.setStyleSheet("""
            QWidget {
                padding: 0px;
                margin: 0px;
            }""")

        self.info_frame = QWidget()
        self.info_frame.setStyleSheet("""
            QWidget {
                padding: 0px;
                border-radius: 20px;
            }""")
        # endregion

        self.vertical_layout = QVBoxLayout()
        self.vertical_layout.setContentsMargins(0, 0, 0, 0)
        self.vertical_layout.addWidget(self.top_bar)
        self.vertical_layout.addWidget(main_frame, stretch=1)

        self.setLayout(self.vertical_layout)
        self.setGeometry(0, 0, 350, 400)
        self.setWindowTitle('Chessbot')

        self.top_bar_layout = QHBoxLayout()
        label = QLabel(text="RoboChess")
        label.setStyleSheet("""
            QLabel {
                font-size: 40px;
                margin: 30px;}
                """
                            )
        self.top_bar_layout.addWidget(label)
        self.top_bar_layout.addStretch()

        label = QLabel()
        pixmap = QPixmap('WZL-Logo.png')

        label.setPixmap(pixmap)
        self.top_bar_layout.addWidget(label)

        self.top_bar.setLayout(self.top_bar_layout)

        self.main_layout = QHBoxLayout()

        self.board_layout = QGridLayout()
        self.image_layout = QVBoxLayout()

        self.main_layout.addLayout(self.board_layout)

        label = TimerWidget("Pieces/black_king.png", "Cobotsen, Magnus", "2:12")
        self.board_layout.addWidget(label, 2, 1)

        # region Images
        # Card around images
        self.image_widget = QWidget()
        self.image_widget.setStyleSheet("""QWidget{
                                                background: #F9F9F9;
                                                border-radius: 12;
                                                padding:4}""")
        self.image_widget.setGraphicsEffect(shadow(8))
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
        self.raw_image_label.setStyleSheet("""
        QLabel {padding:0px;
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
        self.processed_image_label.setStyleSheet("""
        QLabel {padding:0px;
                border-radius: 0px;}""")
        self.processed_image_label.setGraphicsEffect(shadow(12))
        self.image_layout.addWidget(self.processed_image_label)

        self.main_layout.addWidget(self.image_widget)
        # endregion

        self.chessboard_label = QLabel()
        self.chessboard_label.setScaledContents(True)
        self.chessboard_label.setGraphicsEffect(shadow(12))
        self.chessboard_label.setStyleSheet("""
        QLabel {
            border-radius: 20px;
            background-color: #212121;
            padding: 10px}""")

        self.board_layout.addWidget(self.chessboard_label, 1, 0, 5, 1)
        label = TimerWidget("Pieces/king.png", "Spieler", "3:40")
        self.board_layout.addWidget(label, 4, 1)
        # endregion
        self.update_images()
        # region pieces
        self.piecesWidget = QWidget()
        self.piecesWidget.setStyleSheet("""QWidget{
                                                background: #F9F9F9;
                                                border-radius: 12;
                                                padding:4}""")
        self.piecesWidget.setGraphicsEffect(shadow(8))
        self.piecesLayout = QGridLayout(self.piecesWidget)
        label = Card("Pieces/king.png", "König/King", border_radius=8)
        self.piecesLayout.addWidget(label, 0, 0)
        label = Card("Pieces/queen.png", "Dame/Queen", border_radius=8)
        self.piecesLayout.addWidget(label, 0, 1)
        label = Card("Pieces/rook.png", "Turm/Rook", border_radius=8)
        self.piecesLayout.addWidget(label, 0, 2)
        label = Card("Pieces/bishop.png", "Priester/Bishop", border_radius=8)
        self.piecesLayout.addWidget(label, 1, 0)
        label = Card("Pieces/knight.png", "Ritter/Knight", border_radius=8)
        self.piecesLayout.addWidget(label, 1, 1)
        label = Card("Pieces/pawn.png", "Bauer/Pawn", border_radius=8)
        self.piecesLayout.addWidget(label, 1, 2)
        self.board_layout.addWidget(self.piecesWidget, 7, 0)
        # endregion
        self.board_layout.setRowStretch(0, 1)
        self.board_layout.setRowStretch(6, 1)
        self.board_layout.setColumnStretch(2, 1)

        # region Info Layout
        # self.infoLayout = QGridLayout()
        # self.gridLayout.addLayout(self.infoLayout, 1, 0)
        #
        # for i in range(2):
        #     for j in range(4):
        #         label = QLabel(text=f"Info {j}")
        #         label.setStyleSheet("""
        #             QLabel {
        #                 font-size: 40px;
        #                 color: #DDFFFFFF;
        #                 background-color: #00549f;
        #                 text-align: center;
        #                 padding: 10px;
        #                 border-radius: 0px;}
        #                 """)
        #         label.setAlignment(QtCore.Qt.AlignCenter)
        #         label.setGraphicsEffect(shadow(6))
        #
        #         self.infoLayout.addWidget(label, i, j)
        # # endregion
        # for i in range(self.gridLayout.columnCount()):
        #     self.gridLayout.setColumnStretch(i, 1)
        # self.gridLayout.setColumnStretch(0, 2)
        # self.gridLayout.setColumnStretch(2, 1)
        #
        # for i in range(self.gridLayout.rowCount()):
        #     self.gridLayout.setRowStretch(i, 1)

        main_frame.setLayout(self.main_layout)
        self.show()

        application.exec()

    def update_images(self):
        """
        Updates the images of the processing steps
        :return: None
        """
        # raw image
        pixmap = get_sized_image('debug//11_current_bgr_img.jpeg', 380, 380)
        self.raw_image_label.setPixmap(pixmap)

        # processed image
        pixmap = get_sized_image('debug//13_current_crop_chess.jpeg', 380, 380)
        self.processed_image_label.setPixmap(pixmap)

        # chessboard
        pixmap = get_sized_image('current_board.png', 650, 650)
        self.chessboard_label.setPixmap(pixmap)


if __name__ == '__main__':
    _ = Gui()
