import tensorflow as tf
import numpy as np
import PIL
CLASSES = ['b', 'B', 'd', 'D', 'e', 'k', 'K', 'p', 'P', 'r', 'R', 't', 'T']


class Predictor:
    def __init__(self, model_path):
        self.model = tf.keras.models.load_model(model_path)

    @tf.function
    def apply_net(self, image):
        image = tf.expand_dims(image, axis=0)
        predictions = self.model(image)
        return predictions

    def predict(self, image):
        """
        Gives the probabilities for all pieces

        :param image: image as numpy array
        :return: dict with probabilities for each piece
        """
        predictions = self.apply_net(image)

        return dict(zip(CLASSES, predictions.numpy()[0]))

    def get_piece(self, image):
        """
        Calculates the most probable piece

        :param image: image as numpy array
        :return: String representation of most probable piece
        """
        predictions = self.predict(image)
        return max(predictions, key=predictions.get)


def show_example_v1(predictor, path="train_data_labled/*/*.jpeg"):
    import glob
    import random
    from matplotlib import pyplot as plt
    image_paths = glob.glob(path)
    image_path = image_paths[random.randint(0, len(image_paths) - 1)]
    image = PIL.Image.open(image_path)
    predictions = predictor.predict(np.asarray(image.resize((52, 52))))
    piece = max(predictions, key=predictions.get)
    print(predictions)
    print(piece)
    plt.imshow(image)
    plt.show()


def show_example_v2(predictor, path="train_data_labeled_v2/*/*.jpeg"):
    import glob
    import random
    from matplotlib import pyplot as plt
    image_paths = glob.glob(path)
    image_path = image_paths[random.randint(0, len(image_paths) - 1)]
    image = PIL.Image.open(image_path)
    predictions = predictor.predict(np.asarray(image.resize((98, 98))))
    piece = max(predictions, key=predictions.get)
    print(predictions)
    print(piece)
    plt.imshow(image)
    plt.show()


def predict_piece_from_cv_img(predictor_in, img_bgr):
    img_rgb = img_bgr[:, :, [2, 1, 0]]
    img = PIL.Image.fromarray(img_rgb)
    predictions = predictor_in.predict(np.asarray(img.resize((96, 96))))
    piece_de = max(predictions, key=predictions.get)
    if piece_de.isupper():
        col = 'w'
        map_to = ['P', 'B', 'R', 'N', 'K', 'Q']
        map_from = ['B', 'P', 'T', 'R', 'K', 'D']
    else:
        col = 'b'
        map_to = ['p', 'b', 'r', 'n', 'k', 'q']
        map_from = ['b', 'p', 't', 'r', 'k', 'd']

    if piece_de == 'e':
        piece_eng = 'E'
    else:
        ind = map_from.index(piece_de)
        piece_eng = map_to[ind]
    return piece_eng, col, piece_de


if __name__ == '__main__':
    predictor = Predictor("saved_models/model.h5")
    while True:
        # show_example_v1(predictor)
        # show_example_v2(predictor)
        show_example_v2(predictor, path="data_v3_not_labeled/*/*.jpeg")
