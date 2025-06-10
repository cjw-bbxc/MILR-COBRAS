import itertools


class Cluster:
    """
        An instance of the class Cluster represents a single cluster.
        In the case of COBRAS a cluster contains several super-instances.

    """

    def __init__(self, super_instances):
        #: 该集群中的超级实例
        self.super_instances = super_instances
        #: 该集群是否是纯集群（如可视化界面所示）
        self.is_pure = False  # 在可视化界面中，用户可以指示整个类簇是纯的
        self.is_finished = False

    def distance_to(self, other_cluster):
        """
            计算当前聚类和另一个聚类之间的距离
            这等于当前聚类中的两个最接近的超实例之间的距离

        :param other_cluster: 要计算距离的另一个聚类
        :return: 当前聚类与给定的 other_cluster 之间的距离
        """
        super_instance_pairs = itertools.product(self.super_instances, other_cluster.super_instances)
        """
        itertools.product 生成一个迭代器，产生所有可能的超实例对，其中每个元素是一个元组 (super_instance_from_self, super_instance_from_other)。
        
        通过调用 x[0].distance_to(x[1]) 计算了两个超实例之间的距离。最终，min 函数返回这些距离中的最小值，即两个聚类中最接近的超实例之间的距离。

        """
        return min([x[0].distance_to(x[1]) for x in super_instance_pairs])

    def get_comparison_points(self, other_cluster):
        """
        获得两个聚类之间用于比较的数据点。
        这相当于当前聚类中的两个最接近的超实例。
        两个聚类之间的距离通常是通过比较它们的成员（或超实例）之间的距离来计算的。由于选择的是第一个超实例，因此这个函数不考虑找到最近的超实例对，而是简单地选择第一个。
        """
        # 任何超实例都可以，不需要找到最接近的超实例！
        return self.super_instances[0], other_cluster.super_instances[0]

    def get_all_points(self):
        """
        :return: 返回此聚类中所有实例索引的列表
        """
        all_pts = []
        for super_instance in self.super_instances:
            all_pts.extend(super_instance.indices)
        return all_pts

    def cannot_link_to_other_cluster(self, c, cl):
        """
            判断在给定的不能链接约束集 cl 中，当前聚类和聚类 c 是否存在不能链接的情况。

        :param c: 另一个聚类c。
        :param cl: 一组元组，每个元组表示一个不能链接的约束。
        :return: 布尔值，表示当前聚类和给定聚类 c 是否存在不能链接的超实例。
        """
        """
        分别获取当前聚类 (self) 和另一个聚类 (c) 的所有超实例的代表索引。
        si.representative_idx 是超实例的代表索引，即超实例中心点的索引。
        """
        medoids_c1 = [si.representative_idx for si in self.super_instances]
        medoids_c2 = [si.representative_idx for si in c.super_instances]

        """
        使用 itertools.product 生成所有可能的超实例索引对 (x, y)，其中 x 是当前聚类超实例的索引，y 是另一个聚类超实例的索引。
        然后检查每一对 (x, y) 是否在给定的 cl 不能链接的约束集中，如果是，则说明存在一个不能链接的超实例对，即存在不能链接的聚类对。
        """
        # bug 是否可以将该类别继续细分，比如分成两类，然后判断各自的两类是否都存在不能链接的情况
        for x, y in itertools.product(medoids_c1, medoids_c2):
            if (x, y) in cl or (y, x) in cl:
                return True
        return False

