import numpy as np
from cobras_ts.superinstance import SuperInstance


class SuperInstance_kmeans(SuperInstance):

    def __init__(self, data, indices, train_indices, parent=None):
        """
        使用最接近超级实例质心的实例作为超级实例的代表

        :param data: 数据集，大小为 (nb_instances, nb_features)
        :type data: ndarray
        :param indices: 超级实例包含的实例的索引
        :type indices: List[int]
        :param train_indices: 训练数据的索引列表
        :type train_indices: List[int]
        :param parent: 超级实例的父节点
        :type parent: SuperInstance
        """
        # 调用父类构造函数进行初始化
        super(SuperInstance_kmeans, self).__init__(data, indices, train_indices, parent)

        # 计算超级实例的质心
        self.centroid = np.mean(data[indices, :], axis=0)

        # 提取超级实例中属于训练数据的索引
        self.si_train_indices = [x for x in indices if x in train_indices]

        try:
            # 选择距离质心最近的训练数据实例作为代表实例
            self.representative_idx = min(self.si_train_indices,
                                          key=lambda x: np.linalg.norm(self.data[x, :] - self.centroid))
        except:
            raise ValueError('Super instance without training instances')

    def distance_to(self, other_superinstance):
        """
        计算两个超级实例之间的距离，等于它们质心之间的距离

        :param other_superinstance: 另一个超级实例
        :type other_superinstance: SuperInstance_kmeans
        :return: 两个超级实例之间的距离
        :rtype: float
        """
        '''
            self.centroid 是当前超级实例的质心。
            other_superinstance.centroid 是另一个超级实例的质心。
            self.centroid - other_superinstance.centroid 计算了两个质心之间的差异（向量差）。
            np.linalg.norm(...) 计算了该差异向量的欧氏范数，即欧氏距离。
        '''
        return np.linalg.norm(self.centroid - other_superinstance.centroid)
