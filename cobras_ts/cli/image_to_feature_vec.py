import os
import re

import tensorflow.compat.v1 as tf
# from tensorflow.python.platform.gfile import GFile
from tensorflow.python.platform import gfile
import numpy as np
import json


def create_graph(network_path):
    """
        根据给定的网络路径创建图。

    Args:
        network_path (str): 网络路径，默认为 'classify_image_graph_def.pb'。
    """
    if not network_path:
        network_path = 'classify_image_graph_def.pb'

    # 使用 gfile.GFile 读取网络文件
    with gfile.GFile(network_path, 'rb') as f:
        graph_def = tf.GraphDef()
        graph_def.ParseFromString(f.read())
        _ = tf.import_graph_def(graph_def, name='')


def extract_features(list_images, network_path, nums=None):
    """
    提取图像特征。

    Args:
        list_images (list): 包含图像路径的列表。
        network_path (str): 网络路径。

    Returns:
        numpy.ndarray: 包含提取特征的数组。
    """
    nb_features = 2048  # 每个图像的特征维度
    features = np.empty((len(list_images), nb_features))  # 创建一个空数组用于存储提取的特征
    create_graph(network_path)  # 调用 create_graph 函数加载预训练的图像分类网络

    with tf.Session() as sess:

        next_to_last_tensor = sess.graph.get_tensor_by_name('pool_3:0')  # 获取倒数第二个张量

        for ind, image in enumerate(list_images):
            print('Processing %s...' % (image))
            if not gfile.Exists(image):  # 检查图像文件是否存在
                tf.logging.fatal('File does not exist %s', image)

            image_data = gfile.GFile(image, 'rb').read()  # 读取图像数据

            # 运行图并获取特征
            predictions = sess.run(next_to_last_tensor, {'DecodeJpeg/contents:0': image_data})
            features[ind, :] = np.squeeze(predictions)  # 将提取的特征存储到数组中

    # 保存特征向量到文件
    with open(f'datasets/features/{nums}.json', 'w') as f:
        json.dump(features.tolist(), f)
        print("保存到文件中")
    return features


def convert_img_to_feature_vec(dir, network_path=None):
    """
    将图像转换为特征向量。

    Args:
        dir (str): 包含图像的文件夹路径。
        network_path (str): 网络路径。

    Returns:
        tuple: 包含图像路径和对应特征的元组。
    """
    nums = dir.split("/")[-1]
    print("nums", nums)
    print("dir", dir)
    nums = "CXR8-" + nums
    list_images = [dir + '/' + f for f in sorted(os.listdir(dir)) if re.search('jpg|JPG|', f)]

    # 判断datasets下是否存在nums名称的json文件，存在的话，不再提取特征向量
    if os.path.exists(f'datasets/features/{nums}.json'):
        with open(f'datasets/features/{nums}.json', 'r') as f:
            features = np.array(json.load(f))
        print("已读取")
        return list_images, features

    features = extract_features(list_images, network_path, nums)
    # print(features)
    # print(features.shape)
    return list_images, features
