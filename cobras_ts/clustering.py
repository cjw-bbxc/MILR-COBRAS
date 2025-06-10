import collections


class Clustering:
    """
        Clustering 的一个实例代表数据集的完整聚类
        请注意，集群的实例并不总是有效的集群（例如，我们正处于合并阶段的中间）

    """

    def __init__(self, clusters):
        #: 该聚类中的聚类
        self.clusters = clusters

    def construct_cluster_labeling(self):
        """
        :return: 指示此聚类的聚类分配的标签列表
        """

        # 获取每个集群中的所有点
        pts_per_cluster = [cluster.get_all_points() for cluster in self.clusters]

        # 初始化一个预测列表，用于存储每个点的预测标签
        pred = [-1] * sum([len(x) for x in pts_per_cluster])

        # 将点的预测标签设置为对应的集群索引
        for i, pts in enumerate(pts_per_cluster):
            for pt in pts:
                pred[pt] = i

        return pred

    def create_generalized_super_instances(self, si):
        """
            收集“通用超级实例”的列表。
            COBRAS总是将一个超级实例拆分为至少两个新的超级实例。
            如果这些超级实例之间存在必须链接，并且类似地这些超级实例的所有未来分裂之间也存在必须链接，
        则无需考虑这些点属于概念上不同的超级实例（即超级实例对应于不同行为的实例）。
            此过程构造了广义的超级实例：作为子树一部分的超级实例（即叶子），每个子树之间只有必须链接，被收集到一个列表中。
         :param si: 根超级实例
         :return: 超级实例列表，列表中的每个条目对应一个广义超级实例，可能包含几个超级实例
        """
        # 获取所有叶子超级实例
        leaves = si.get_leaves()

        # 初始化标志，指示是否所有叶子超级实例都属于同一个集群
        all_in_same_cluster = True
        cur_cluster = None

        # 遍历集群以查找包含第一个叶子的集群
        for c in self.clusters:
            if leaves[0] in c.super_instances:
                cur_cluster = c
                break

        # 检查所有叶子是否属于同一集群
        for l in leaves:
            if l not in cur_cluster.super_instances:
                all_in_same_cluster = False
                break

        # 如果所有叶子属于同一集群，则返回包含所有叶子的列表
        if all_in_same_cluster:
            return [leaves]
        else:
            # 如果叶子属于不同的集群，则递归调用 create_generalized_super_instances
            generalized_leaves = []
            for l in si.children:
                generalized_leaves.extend(self.create_generalized_super_instances(l))
            return generalized_leaves

    def get_cluster_to_generalized_super_instance_map(self):
        """
        构建一个映射，将每个聚类与其对应的广义超级实例集合关联起来。
         :return: 映射，其中键是聚类，值是广义超级实例集合
        """
        # 获取广义超实例集合  这里使用了第一个聚类的第一个超级实例的根作为参数。
        generalized_super_instance_sets = self.create_generalized_super_instances(
            self.clusters[0].super_instances[0].get_root())

        # 将每个集群映射到其叶子  创建一个默认 dict，用于映射每个聚类到其关联的广义超级实例集合。
        cluster_to_si = collections.defaultdict(list)
        for cluster in self.clusters:
            to_delete = []  # 初始化一个空列表，用于存储需要在 generalized_super_instance_sets 中删除的广义超级实例集合。
            for l in generalized_super_instance_sets:
                if l[0] in cluster.super_instances:  # 检查广义超级实例集合的第一个超级实例是否属于当前聚类。
                    cluster_to_si[cluster].append(l)  # 如果属于当前聚类，则将该广义超级实例集合添加到映射中。
                    to_delete.append(l)  # 同时将该广义超级实例集合添加到待删除列表中。

            for l in to_delete:
                generalized_super_instance_sets.remove(l)  # 从 generalized_super_instance_sets 中删除与某个聚类相关联的广义超级实例集合。

        # 统计每个聚类中包含的实例数量
        all_instances_ct = 0
        for k in cluster_to_si:  # 遍历映射中的每个聚类。
            for l in cluster_to_si[k]:  # 遍历聚类关联的每个广义超级实例集合。
                for x in l:  # 遍历广义超级实例集合中的每个超级实例。
                    all_instances_ct += len(x.indices)  # 将每个超级实例包含的实例数量累加到总数中。

        return cluster_to_si  # 返回映射，其中每个聚类关联到其对应的广义超级实例集合。
