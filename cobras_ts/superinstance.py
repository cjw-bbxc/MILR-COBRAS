import abc


class SuperInstance:
    """
        A class representing a super-instance used in the COBRAS algorithm
    """

    def __init__(self, data, indices, train_indices, parent=None):
        """

        :param data: 完整的数据集。
        :param indices: 超实例中的实例索引列表。
        :param train_indices: 所有训练实例的索引（数据集的训练部分）。
        :param parent: 可选参数，表示超实例的父实例。默认为 None，即没有父实例。
        """
        if not isinstance(indices, list):
            raise ValueError('Should give a list of indices as input to SuperInstance...')

        self.data = data
        #:  此超级实例中实例的索引
        self.indices = indices
        #: 此超级实例中的训练实例的索引
        self.train_indices = [x for x in indices if x in train_indices]
        #: 我们过去是否尝试过拆分这个超级实例但失败了
        self.tried_splitting = False
        #: 超实例的代表性实例索引
        self.representative_idx = None

        self.children = None
        self.parent = parent

    def get_representative_idx(self):
        """
        :return: 获取超实例的代表性实例索引
        """
        try:
            return self.representative_idx
        except:
            raise ValueError('Super instances without training instances')

    @abc.abstractmethod
    def distance_to(self, other_superinstance):
        """
            计算到给定超级实例的距离
            这是 COBRAS 变体特有的

        :param other_superinstance: 计算距离的超级实例
        :return: 该超级实例与给定的 other_superinstance 之间的距离
        """
        return

    # 获取超实例的所有叶子节点
    def get_leaves(self):
        if self.children is None:
            return [self]
        else:
            d = []
            for s in self.children:
                d.extend(s.get_leaves())
            return d

    # 获取超实例的根节点
    def get_root(self):
        if self.parent is None:
            return self
        else:
            return self.parent.get_root()
