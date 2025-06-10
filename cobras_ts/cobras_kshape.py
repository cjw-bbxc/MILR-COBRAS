import numpy as np
from kshape.core import kshape, _sbd
from cobras_ts.superinstance_kshape import SuperInstance_kShape

from cobras_ts.cobras import COBRAS


class COBRAS_kShape(COBRAS):

    def split_superinstance(self, si, k):
        """
            使用 kshape 聚类划分给定的超级实例
        """
        # bug 数据的维度问题
        # self.data = self.data[:, np.newaxis]
        print(self.data.shape)
        pred = kshape(self.data[si.indices, :], k)

        # 确保所有的超级实例至少包含一个训练实例
        # 没有训练实例的超级实例将与最近的包含训练实例的超级实例合并
        training = []
        no_training = []

        for new_si_centroid, new_si_idx in pred:
            # 从超级实例索引转换为全局索引
            cur_indices = [si.indices[idx] for idx in new_si_idx]

            si_train_indices = [x for x in cur_indices if x in self.train_indices]
            if len(si_train_indices) != 0:
                training.append(SuperInstance_kShape(self.data, cur_indices, self.train_indices, new_si_centroid, si))
            else:
                no_training.append((cur_indices, new_si_centroid))

        for indices, centroid in no_training:
            # 没有训练点的索引集合与其最近的超级实例合并
            # 接近程度基于SBD中心
            closest_train = None
            closest_train_dist = np.inf
            for training_si in training:
                cur_dist, _ = _sbd(training_si.sbd_centroid, centroid)
                if cur_dist < closest_train_dist:
                    closest_train_dist = cur_dist
                    closest_train = training_si
            closest_train.indices.extend(indices)

        si.children = training

        return training

    def create_superinstance(self, indices, parent=None):
        """
            Creates a super-instance of type SuperInstance_kShape
        """
        return SuperInstance_kShape(self.data, indices, self.train_indices, parent)
