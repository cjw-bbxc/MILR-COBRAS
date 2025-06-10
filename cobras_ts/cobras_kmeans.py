import numpy as np
from cobras_ts.superinstance_kmeans import SuperInstance_kmeans
from cobras_ts.cobras import COBRAS

from sklearn.cluster import KMeans


class COBRAS_kmeans(COBRAS):

    def split_superinstance(self, si, k):
        """
            使用 k-means 划分给定的超级实例

        Args:
            si (SuperInstance): 要拆分的超级实例
            k (int): 新的超级实例的数量

        Returns:
            (List[SuperInstance_kmeans]): 一个包含新的超级实例的列表

        """

        # 从原始数据中提取当前超级实例的数据
        data_to_cluster = self.data[si.indices, :]
        # 使用 K-means 进行聚类
        km = KMeans(k)
        km.fit(data_to_cluster)

        # 获取聚类结果
        split_labels = km.labels_.astype(np.int)

        # 分离具有训练数据和没有训练数据的新超级实例
        training = []
        no_training = []

        for new_si_idx in set(split_labels):
            # 将聚类结果的索引映射回全局索引
            cur_indices = [si.indices[idx] for idx, c in enumerate(split_labels) if c == new_si_idx]

            si_train_indices = [x for x in cur_indices if x in self.train_indices]
            if len(si_train_indices) != 0:
                # 如果新超级实例包含训练数据，则创建 SuperInstance_kmeans 对象并添加到 training 列表中
                training.append(SuperInstance_kmeans(self.data, cur_indices, self.train_indices, si))
            else:
                # 如果新超级实例不包含训练数据，则将其添加到 no_training 列表中
                no_training.append((cur_indices, np.mean(self.data[cur_indices, :], axis=0)))

        # 将没有训练数据的新超级实例分配到距离最近的包含训练数据的超级实例中
        for indices, centroid in no_training:
            closest_train = min(training, key=lambda x: np.linalg.norm(self.data[x.representative_idx, :] - centroid))
            closest_train.indices.extend(indices)

        # 将新的超级实例作为子节点赋给原始超级实例
        si.children = training

        return training

    def create_superinstance(self, indices, parent=None):
        """
            创建一个 SuperInstance_kmeans 类型的超级实例

        :param indices: 新超级实例包含的实例的索引
        :type indices: List[int]
        :param parent: 新超级实例的父节点
        :type parent: SuperInstance
        :return: 新的超级实例
        :rtype: SuperInstance_kmeans
        """

        return SuperInstance_kmeans(self.data, indices, self.train_indices, parent)
