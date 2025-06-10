import abc
import itertools
import sys
import time
import copy

import numpy as np
import requests

from cobras_ts.cluster import Cluster

from cobras_ts.clustering import Clustering
from prolog.PrologUtils import PrologInstance
from results import valuation


class COBRAS(abc.ABC):
    def __init__(self, data, querier, max_questions, train_indices=None, store_intermediate_results=True, queries=0):
        """
        COBRAS clustering

        :param data: Data set numpy array of size (nb_instances,nb_features)
        :type data: ndarray
        :param querier: 一个 Querier 对象，用于回答实例是否通过必须链接（must-link）或不能链接（cannot-link）。
        :type querier: Querier
        :param max_questions: 允许提出的最大问题数，聚类在达到此数目后停止。
        :type max_questions: int
        :param train_indices: 训练数据的索引列表
        :type train_indices: 列表List
        :store_intermediate_results: 是否存储中间结果，默认为 True。
        :type train_indices: 布尔值bool
        """
        self.data = data
        self.querier = querier
        self.max_questions = max_questions
        self.store_intermediate_results = store_intermediate_results

        if train_indices is None:
            self.train_indices = range(self.data.shape[0])
        else:
            self.train_indices = train_indices

        self.clustering = None
        self.split_cache = dict()
        self.start_time = None
        self.intermediate_results = []
        self.ml = None
        self.cl = None
        self.prolog = PrologInstance()

    def cluster(self):
        """Perform clustering

        :return: if cobras.store_intermediate_results is set to False, 返回单个 Clustering 对象
                 if cobras.store_intermediate_results is set to True, 返回包含以下项目的元组:
                     - a :class:`~clustering.Clustering` 对象代表最终聚类结果
                     - 每个查询的中间聚类标签列表（每个项目都是一个聚类标签列表）
                     - 每个查询的时间戳列表
                     - 查询的必须链接约束列表
                     - 查询的不能链接约束列表
        """
        self.start_time = time.time()

        # 初始情况下，只有一个包含所有数据索引的超实例
        # （即 list(range(self.data.shape[0]))）
        initial_superinstance = self.create_superinstance(list(range(self.data.shape[0])))

        # todo 定义 must-link 和 can-not-link
        self.ml = []
        self.cl = []

        self.clustering = Clustering([Cluster([initial_superinstance])])

        # 确定初始超实例的分裂级别
        # 然后分裂超实例，并为每个新创建的超实例创建一个新簇
        initial_k = self.determine_split_level(initial_superinstance,
                                               copy.deepcopy(self.clustering.construct_cluster_labeling()))

        # 拆分超级实例，并将每个新的超级实例放在自己的集群中
        superinstances = self.split_superinstance(initial_superinstance, initial_k)
        self.clustering.clusters = []
        for si in superinstances:
            self.clustering.clusters.append(Cluster([si]))

        # 第一步是自底向上合并
        # 得到的集群是我们拥有的最好的集群，因此将其作为第一个有效的集群
        self.merge_containing_clusters(copy.deepcopy(self.clustering.construct_cluster_labeling()))
        last_valid_clustering = copy.deepcopy(self.clustering)

        # 当我们未达到最大问题数时
        while len(self.ml) + len(self.cl) < self.max_questions:
            # 通知查询器有了新的聚类，以便将此显示给用户
            self.querier.update_clustering(self.clustering)

            # 检查集群后，用户可能会感到满意
            # 让查询器检查集群过程是否应该继续
            # 注意：此时仅用于笔记本查询器
            if not self.querier.continue_cluster_process():
                break

            # 选择下一个要拆分的超级实例
            to_split, originating_cluster = self.identify_superinstance_to_split()
            if to_split is None:
                break

            # 聚类存储用于保存最后一个有效聚类
            clustering_to_store = None
            if self.intermediate_results:
                clustering_to_store = self.clustering.construct_cluster_labeling()

            # 从包含超级实例的集群中删除要拆分的超级实例
            originating_cluster.super_instances.remove(to_split)
            if len(originating_cluster.super_instances) == 0:
                self.clustering.clusters.remove(originating_cluster)

            # - 拆分阶段 -
            # 确定分裂级别
            split_level = self.determine_split_level(to_split, clustering_to_store)

            # 拆分选择的超实例
            new_super_instances = self.split_superinstance(to_split, split_level)

            # 将新的超级实例添加到集群中（每个都在自己的集群中）
            new_clusters = self.add_new_clusters_from_split(new_super_instances)
            if not new_clusters:
                # 拆分超实例可能不会导致新聚类：
                # 例如，一个超实例包含2个点，其中一个在测试集中
                # 在这种情况下，超实例可以拆分为两个新的超实例，但这些将立即合并，
                # 因为我们不能有仅包含测试点的超实例（无法查询这些点）
                # 此情况处理此问题，我们简单地将超实例添加回其来源的聚类，
                # 并设置 already_tried 标志以确保我们不再尝试拆分此超实例
                originating_cluster.super_instances.append(to_split)
                to_split.tried_splitting = True
                to_split.children = None

                if originating_cluster not in self.clustering.clusters:
                    self.clustering.clusters.append(originating_cluster)

                continue
            else:
                self.clustering.clusters.extend(new_clusters)

            # 执行合并阶段
            fully_merged = self.merge_containing_clusters(clustering_to_store)
            # 如果合并阶段能够在达到查询限制之前完成
            # 当前聚类是有效聚类
            if fully_merged:
                last_valid_clustering = copy.deepcopy(self.clustering)

        # 聚类过程已完成
        # 将聚类结果更改为最后一个有效聚类
        self.clustering = last_valid_clustering

        # 根据 self.store_intermediate_results 包含的内容返回正确的结果
        if self.store_intermediate_results:
            return self.clustering, [clust for clust, _, _ in self.intermediate_results], [runtime for _, runtime, _ in
                                                                                           self.intermediate_results], self.ml, self.cl
        else:
            return self.clustering

    @abc.abstractmethod
    def split_superinstance(self, si, k):
        """ 将超实例 si 拆分为 k 个新的超实例

        :param si: 需要拆分的超实例
        :type si: SuperInstance
        :param k: 新的超实例的期望数量
        :type k: int
        :return: 新超实例的列表
        :rtype: List[SuperInstance]
        """
        return

    @abc.abstractmethod
    def create_superinstance(self, indices, parent=None):
        """ 创建一个新的超级实例，该实例包含给定的实例并具有给定的父实例

        :param indices: 实例的索引列表，这些实例将包含在新的超实例中
        :type indices: List[int]
        :param parent: 此超实例的腹肌超实例，默认为 None
        :type parent: SuperInstance
        :return: 新的超级实例
        """
        return

    def determine_split_level(self, superinstance, clustering_to_store):
        """ 使用少量查询确定给定超级实例的拆分级别

        对于在执行该方法期间提出的每个查询，给定的clustering_to_store将作为中间结果存储。
        提供的 clustering_to_store clustering_tore应该是最后一个可用的有效集群

        :return: 拆分级别 k
        :rtype: int
        """
        # 需要在这里进行“深度复制”，我们将对其进行几次拆分，以确定适当的拆分
        # level
        si = self.create_superinstance(superinstance.indices)

        must_link_found = False
        # 设置最大拆分级别为超实例中实例的数量
        max_split = len(si.indices)
        split_level = 0

        while not must_link_found and len(self.ml) + len(self.cl) < self.max_questions:

            if len(si.indices) == 2:
                # 如果要拆分的超实例只包含两个元素，将其拆分为包含一个元素的两个超实例
                new_si = [self.create_superinstance([si.indices[0]]), self.create_superinstance([si.indices[1]])]
            else:
                # 否则使用 K-means 进行拆分
                # note 需要事先给定拆分的个数，或许可以变换为其它的聚类核心算法
                new_si = self.split_superinstance(si, 2)

            if len(new_si) == 1:
                # 在此分支上无法进一步拆分，达到了拆分级别
                split_level = max([split_level, 1])
                split_n = 2 ** int(split_level)
                return min(max_split, split_n)

            s1 = new_si[0]
            s2 = new_si[1]
            # 选择两个类别的代表者让用户判断
            # bug 选择的时候可能会选到该类中唯一一个不属于此类的，然后会导致将这个新的类别划入不属于它的其它纯类别从而导致污染聚类
            pt1 = min([s1.representative_idx, s2.representative_idx])
            pt2 = max([s1.representative_idx, s2.representative_idx])

            # 查询是否存在必须链接约束
            if self.querier.query_points(pt1, pt2):
                # todo 添加到 ml 中
                self.ml.append((pt1, pt2))
                self.prolog.add_must_link(pt1, pt2)
                # 查找是否存在隐藏的链接，如果存在，则全部加入ml中
                mls = self.prolog.valid_all_must_link()
                for m in mls:
                    if ((m['X'], m['Y']) not in self.ml) and ((m['Y'], m['X']) not in self.ml):
                        # print('m', m)
                        self.ml.append((m['X'], m['Y']))
                #  检查是否存在冲突的约束，将冲突从cl和ml中全部去除
                confs = self.prolog.conflict_all_link()
                for c in confs:
                    # 将冲突从cl和ml中全部去除
                    if (c['X'], c['Y']) in self.cl:
                        self.cl.remove((c['X'], c['Y']))
                    if (c['Y'], c['X']) in self.cl:
                        self.cl.remove((c['X'], c['Y']))
                    if (c['X'], c['Y']) in self.ml:
                        self.ml.remove((c['X'], c['Y']))
                    if (c['Y'], c['X']) in self.cl:
                        self.ml.remove((c['X'], c['Y']))
                    print('检测到冲突：', c)
                print('ml', self.ml)
                must_link_found = True
                if self.store_intermediate_results:
                    # 存储中间结果
                    self.intermediate_results.append(
                        (clustering_to_store, time.time() - self.start_time, len(self.ml) + len(self.cl)))
                continue
            else:
                # 不是成对约束，即 cannot-link
                self.cl.append((pt1, pt2))
                self.prolog.add_cannot_link(pt1, pt2)
                print('cl:', self.cl)
                # 划分等级 +1
                split_level += 1
                if self.store_intermediate_results:
                    self.intermediate_results.append(
                        (clustering_to_store, time.time() - self.start_time, len(self.ml) + len(self.cl)))

            si_to_choose = []
            if len(s1.train_indices) >= 2:
                si_to_choose.append(s1)
            if len(s2.train_indices) >= 2:
                si_to_choose.append(s2)

            # 如果没有可拆分的超实例，则达到最大拆分级别
            if len(si_to_choose) == 0:
                split_level = max([split_level, 1])
                split_n = 2 ** int(split_level)
                return min(max_split, split_n)

            # 选择包含最少实例的超实例进行下一轮拆分
            # fixme 为什么是最少的？
            si = min(si_to_choose, key=lambda x: len(x.indices))

        # 计算最终拆分级别，确保不超过最大拆分级别
        split_level = max([split_level, 1])
        split_n = 2 ** int(split_level)
        return min(max_split, split_n)

    def add_new_clusters_from_split(self, sis):
        """
            给定一个超级实例列表，创建一个包含每个超实例的簇列表

        :param sis: 超实例列表
        :return: 簇列表 ( :class:'~cluster.Cluster' )
        """
        new_clusters = []
        # 为每个超实例创建一个新的簇
        for x in sis:
            new_clusters.append(Cluster([x]))

        # 如果只有一个簇，返回 None
        if len(new_clusters) == 1:
            return None
        else:
            return new_clusters

    def merge_containing_clusters(self, clustering_to_store):
        """
            在当前聚类上执行合并阶段
            todo 是否为合并的关键时刻

        :param clustering_to_store: 最后一个有效的聚类，该聚类作为合并阶段提出的每个查询的中间结果存储
        :return: 指示合并阶段是否能够在达到查询限制之前完成的布尔值
        """
        query_limit_reached = False
        merged = True
        # 在合并阶段循环，知道没有可以合并的簇或达到最大问题数
        while merged and len(self.ml) + len(self.cl) < self.max_questions:

            # 获得尚未完成的簇
            clusters_to_consider = [cluster for cluster in self.clustering.clusters if not cluster.is_finished]

            # 获取所有可能的簇对
            cluster_pairs = itertools.combinations(clusters_to_consider, 2)

            # 过滤掉不能链接到其他簇的簇对
            cluster_pairs = [x for x in cluster_pairs if
                             not x[0].cannot_link_to_other_cluster(x[1], self.cl)]

            # 根据两个簇之间的距离排序簇对
            cluster_pairs = sorted(cluster_pairs, key=lambda x: x[0].distance_to(x[1]))

            merged = False

            # 遍历排序后的簇对
            for x, y in cluster_pairs:

                # 如果两个簇不能链接，则继续下一个簇对
                if x.cannot_link_to_other_cluster(y, self.cl):
                    continue

                # 获取两个簇的比较点
                bc1, bc2 = x.get_comparison_points(y)
                pt1 = min([bc1.representative_idx, bc2.representative_idx])
                pt2 = max([bc1.representative_idx, bc2.representative_idx])

                # note 如果比较点是必须链接的，则合并两个簇
                # todo
                if (pt1, pt2) in self.ml:
                    x.super_instances.extend(y.super_instances)
                    self.clustering.clusters.remove(y)
                    merged = True
                    break

                # 如果达到最大问题数，则标记查询限制已达到
                if len(self.ml) + len(self.cl) == self.max_questions:
                    query_limit_reached = True
                    break

                # 查询比较点是否必须链接
                if self.querier.query_points(pt1, pt2):
                    x.super_instances.extend(y.super_instances)
                    self.clustering.clusters.remove(y)
                    self.ml.append((pt1, pt2))
                    # 使用Prolog检测是否还存在相关的链接，如果有，则存入ml中。
                    # 首先得到所有的ml
                    # self.querier.get_all_ml()

                    merged = True

                    if self.store_intermediate_results:
                        self.intermediate_results.append(
                            (clustering_to_store, time.time() - self.start_time, len(self.ml) + len(self.cl)))
                    break
                else:
                    self.cl.append((pt1, pt2))

                    if self.store_intermediate_results:
                        self.intermediate_results.append(
                            (clustering_to_store, time.time() - self.start_time, len(self.ml) + len(self.cl)))

        fully_merged = not query_limit_reached and not merged

        # 如果存储中间结果且不是起始级别，则更换新最后一个中间结果
        if fully_merged and self.store_intermediate_results:
            self.intermediate_results[-1] = (
                self.clustering.construct_cluster_labeling(), time.time() - self.start_time,
                len(self.ml) + len(self.cl))
        return fully_merged

    def identify_superinstance_to_split(self):
        """
            从当前聚类（self.clustering）中选择下一个需要拆分的超实例。
            选择包含最多实例的超实例。

            以下类型的超实例将被排除在选择之外：

            - 由 Querier 标记为纯净或已完成的簇中的超实例
            - 无法成功拆分的超实例将被排除
            - 具有少于2个训练实例的超实例

            :return: 选定的用于拆分的超实例和其来源的簇
            :rtype: Tuple[SuperInstance, Cluster]
        """

        # 如果只有一个簇且该簇中只有一个超实例，则返回该超实例和簇
        if len(self.clustering.clusters) == 1 and len(self.clustering.clusters[0].super_instances) == 1:
            return self.clustering.clusters[0].super_instances[0], self.clustering.clusters[0]

        superinstance_to_split = None
        max_heur = -np.inf
        originating_cluster = None

        # 遍历每个簇和簇中的每个超实例
        for cluster in self.clustering.clusters:

            # 排除纯净的簇
            if cluster.is_pure:
                continue

            # 排除已完成的簇
            if cluster.is_finished:
                continue

            for superinstance in cluster.super_instances:
                # 排除已经尝试拆分的超实例
                if superinstance.tried_splitting:
                    continue

                # 排除只包含一个实例的超实例
                if len(superinstance.indices) == 1:
                    continue

                # 排除训练实例少于2个的超实例
                if len(superinstance.train_indices) < 2:
                    continue

                # 选择包含最多实例的超实例
                if len(superinstance.indices) > max_heur:
                    superinstance_to_split = superinstance
                    max_heur = len(superinstance.indices)
                    originating_cluster = cluster

        # 如果没有可拆分的超实例，则返回 None
        if superinstance_to_split is None:
            return None, None

        # 返回选定的超实例和其来源的簇
        return superinstance_to_split, originating_cluster

    def news(self):
        filename = sys.argv[5].split(" ")[3].split("/")[2][5:]  # imagenet-10-10
        true_labels = valuation.get_true_labels_imagenet_with_name(filename)
        print(self.clustering.clusters)
        self.CA = valuation.CA(true_labels, self.clustering.clusters)
        print("CA：", self.CA)
        # print(self.CA)
        # 当CA为100%时，停止分裂，通知微信
        if self.CA == 1.0:
            requests.get('https://wx.xtuis.cn/b5TYeRdysuMwPP3jl4AOVfIqM.send?text=当前数据已完成')
