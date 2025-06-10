import os
import random
import signal
import sys
import threading
import time
from functools import partial

from bokeh.layouts import row, column
from bokeh.models import Button, Toggle
from bokeh.models.widgets import Div
from tornado import gen

from prolog.PrologUtils import PrologInstance
from .querier import Querier

sys.path.append(os.getcwd())




colors = ["#cc6600", "#a0a0a0", "#00cccc", "#0066cc", "#0000cc"]


@gen.coroutine
def update(bokeh_layout, q1, q2, iteration, num_queries, fns, button_ml, button_cl):
    topdiv = Div(
        text="<img width=512 height=100 src=\'webapp_images/static/cobras_logo.png\'> <br><font size=\"2\"> <h3> # queries answered:  " + str(
            num_queries) + " </h3> </font>", css_classes=['top_title_div'],
        width=500, height=160)
    bokeh_layout.children[0] = topdiv

    # This is the only thing that does not give glitches: making new figures each time.
    # Much better would probably be to put a figure once, and simply update the plot data.
    # This does not work, however, lines seem to frequently disappear for some unknown reason.

    q1 = Div(text="<img width=150 height=150 src='webapp_images/static/to_cluster/" + fns[q1].split('/')[-1] + "'>")
    q2 = Div(text="<img width=150 height=150 src='webapp_images/static/to_cluster/" + fns[q2].split('/')[-1] + "'>")

    div2 = Div(text="<h2> 这两张图片的内容是否属于同一个聚类？ </h2>", css_classes=['title_div'],
               width=500, height=60, name='wopwopwop')

    bokeh_layout.children[1] = div2

    bokeh_layout.children[2] = row(q1, q2)

    bokeh_layout.children[3] = column(button_ml, button_cl)


def cluster_is_pure(metadata, attr, old_value, new_value):
    metadata["cluster"].is_pure = not metadata["cluster"].is_pure


def cluster_is_finished(metadata, attr, old_value, new_value):
    metadata["cluster"].is_finished = not metadata["cluster"].is_finished


@gen.coroutine
def remove_cluster_indicators(querier, bokeh_layout):
    length = len(bokeh_layout.children)
    print("\n\n")
    print('are we in remove_cluster_indicators??')
    # print(bokeh_layout.children[2])
    bokeh_layout.children[2] = row()
    for col in bokeh_layout.children[1].children:
        # print(col)
        col.children[1] = row()
        col.children[2] = row()

    querier.finished_indicating = True


# 聚类完成的界面
@gen.coroutine
def cluster_finished_indicator(querier, bokeh_layout):
    print('finish cluster')
    # print(bokeh_layout.children)

    bokeh_layout.children[2] = row()
    bokeh_layout.children[3] = row()

    finished_div = Div(text="<h1> 聚类结果已完成 </h1>", css_classes=['title_div'], width=800, height=160)
    bokeh_layout.children[3] = finished_div

    querier.finished_indicating = True
    querier.finished_cluster = True
    print(querier)


def save_clustering_results(clusters, queries):
    # names = sys.argv[5].split("/")
    # name = names[2] + "-" + names[3]
    name = sys.argv[5].split(" ")[3].split("/")[-1]
    # 将聚类结果转换为可以序列化的格式
    with open("results/" + name + "-" + str(queries) + "-end.txt", "w") as file:
        for cluster_id, cluster in enumerate(clusters):
            for member_id in cluster:
                # 写入成员ID和其所属的类别ID
                file.write(f"{member_id} {cluster_id}\n")


def save_temp_clustering_results(clusters, queries):
    # 将聚类结果转换为可以序列化的格式
    # note 输出文件名
    # names = sys.argv[5].split("/")
    # print(names)
    # name = names[2] + "-" + names[3]
    name = sys.argv[5].split(" ")[3].split("/")[-1]

    # 判断是否存在名为 name 的文件夹
    if not os.path.exists("results/" + name):
        os.makedirs("results/" + name)

    with open("results/" + name + "/" + name + "-" + str(queries) + ".txt", "w") as file:
        for cluster_id, cluster in enumerate(clusters):
            for member_id in cluster:
                # 写入成员ID和其所属的类别ID
                file.write(f"{member_id} {cluster_id}\n")


def wait_for_finish_and_stop(querier):
    while not querier.finished_cluster:
        time.sleep(1)

    # 条件满足，现在停止服务器
    os.kill(os.getppid(), signal.SIGTERM)


def remove_cluster_indicators_callback(querier, bokeh_layout, bokeh_doc, clustering=None, cluster_indices=None,
                                       queries=0, prolog=None):
    print("\n\n")

    # TODO1 判断 clustering 中所有的聚类结果是否都是 cluster_is_pure ，如果是，则保存结果并结束聚类，不是则继续执行下面的两行代码
    all_clusters_ok = all(cluster.is_pure or cluster.is_finished for cluster in clustering)

    # 判断是否存在已经分类完成的结果
    is_finished_points = []
    for cluster in clustering:
        if cluster.is_finished:
            # 将该类从prolog的实例中移除
            cs = cluster.get_all_points()
            is_finished_points.extend(cs)
    prolog.del_all_unused_facts(set(is_finished_points))

    if all_clusters_ok:
        # 保存结果并结束聚类
        print("所有聚类都是纯净的，保存结果并结束聚类。")
        save_clustering_results(cluster_indices, queries)
        # 显示聚类完成的Label
        bokeh_doc.add_next_tick_callback(
            partial(cluster_finished_indicator, querier=querier, bokeh_layout=bokeh_layout))

        # 尝试停止Bokeh服务器并退出程序
        wait_thread = threading.Thread(target=wait_for_finish_and_stop, args=(querier,))
        wait_thread.start()
    else:
        print("do we get in this callback?????")
        bokeh_doc.add_next_tick_callback(partial(remove_cluster_indicators, querier=querier, bokeh_layout=bokeh_layout))
        # 得出所有结果，并根据初始结果进行对比，得出准确率，并保存结果
        save_temp_clustering_results(cluster_indices, queries)


@gen.coroutine
def update_clustering(querier, bokeh_layout, bokeh_doc, data, clustering, cluster_indices, representatives, fns,
                      queries, prolog):
    plot_width = int(800 / len(clustering))
    plot_height = int(plot_width / 2)

    plots = []
    cols = []

    # print("data-----", data)

    ctr = 0
    maxlen = sys.argv[5].split("/")[3]
    print('cluster_indices', cluster_indices)
    for c, c_idxs, cluster_representatives in zip(clustering, cluster_indices, representatives):

        print(f"\n第{ctr + 1}个簇", end=" ")
        print("不是一类" if (max(c_idxs) - min(c_idxs)) > int(maxlen) else '是一类', end=" ")
        print("已点击" if c.is_finished or c.is_pure else "未点击")
        print('类簇包含的元素个数：', len(c_idxs))
        print('元素坐标：', c_idxs)
        # 判断 c_idxs 中是否是同一类元素

        # 设置单类的最大显示数量 个数
        n_to_plot = min(1010, len(c_idxs))

        random_selection = random.sample(c_idxs, n_to_plot)

        table_str = "<div class=\"results\"><h3>Cluster " + str(ctr + 1) + " - 目前包含" + str(
            len(c_idxs)) + "个元素</h3><table><tr> "
        for i in range(n_to_plot):
            table_str += "<td><img width=65 height=65 src='webapp_images/static/to_cluster/" + \
                         fns[random_selection[i]].split('/')[-1] + "'></td>"
            if (i + 1) % 5 == 0:
                table_str += "</tr><tr>"

        table_str += "</tr></table></div>"

        if ctr % 2 == 0:
            table_str += "<br/><br/>"

        ctr += 1

        test_div = Div(text=table_str, width=500)

        button = Toggle(label="该类别是纯类别！！", active=c.is_pure)
        button.on_change("active", partial(cluster_is_pure, {"cluster": c}))

        button2 = Toggle(label="该类别是纯类别并且已经聚类完成！！", active=c.is_finished)
        button2.on_change("active", partial(cluster_is_finished, {"cluster": c}))

        cols.append(column(test_div, button, button2))

    topdiv = Div(
        text="<img width=512 height=100 src=\'webapp_images/static/cobras_logo.png\'> <br><font size=\"2\"> </font>",
        css_classes=['top_title_div'],
        width=500, height=120)
    bokeh_layout.children[0] = topdiv

    bokeh_layout.children[1] = row(cols)

    finished_indicating = Button(label="展示更多的聚类选项", button_type="danger")
    finished_indicating.on_click(
        partial(remove_cluster_indicators_callback, querier=querier, bokeh_layout=bokeh_layout, bokeh_doc=bokeh_doc,
                clustering=clustering, cluster_indices=cluster_indices, queries=queries, prolog=prolog))

    bokeh_layout.children[2] = row(finished_indicating)

    bokeh_layout.children[3] = Div(text="")


class VisualImageQuerier(Querier):

    def __init__(self, data, bokeh_doc, bokeh_layout, fns, button_ml, button_cl):
        super(VisualImageQuerier, self).__init__()

        self.data = data
        self.fns = fns

        self.bokeh_doc = bokeh_doc
        self.bokeh_layout = bokeh_layout

        self.query_answered = False
        self.query_result = None

        self.iteration = 0
        self.n_queries = 0

        self.finished_indicating = False

        self.button_ml = button_ml
        self.button_cl = button_cl
        self.prolog = PrologInstance()

    def query_points(self, idx1, idx2):

        # 在这里，使用 time.sleep(0.8) 来暂停程序执行，可能是为了解决与 Bokeh（一个交互式可视化库）的问题。
        time.sleep(0.8)  # to fix (?) mysterious issue with bokeh..
        # 通过 Bokeh 的 add_next_tick_callback 函数添加一个回调函数，该回调函数似乎与更新相关的图形界面有关。
        self.bokeh_doc.add_next_tick_callback(
            partial(update, bokeh_layout=self.bokeh_layout, q1=idx1, q2=idx2, iteration=self.iteration,
                    num_queries=self.n_queries, fns=self.fns, button_ml=self.button_ml, button_cl=self.button_cl))
        # 在一个无限循环中等待，直到 self.query_answered 变为 True。这个变量可能在其他地方被设置为 True，表示查询已经得到了答案。
        while not self.query_answered:
            pass
        # 将 self.query_answered 重新设置为 False，以便在下一次查询之前准备好。
        self.query_answered = False
        # 递增查询计数器。
        self.n_queries += 1

        return self.query_result

    def finished_indicating(self):
        return self.finished_indicating

    def update_clustering(self, clustering):

        self.finished_indicating = False

        # we basically have to cache everything here, as it all can be modified in the main cobras loop while
        # the plotting code is running
        clusters = []
        cluster_indices = []
        si_representatives = []
        for cluster in clustering.clusters:
            clusters.append(cluster)
            cluster_indices.append(cluster.get_all_points())
            si_representatives.append([si.representative_idx for si in cluster.super_instances])

        time.sleep(0.8)  # to fix (?) mysterious issue with bokeh.
        # print('clusters:', clusters)
        # print(cluster.super_instances for cluster in clusters)
        self.bokeh_doc.add_next_tick_callback(
            partial(update_clustering, querier=self, bokeh_layout=self.bokeh_layout, bokeh_doc=self.bokeh_doc,
                    data=self.data, clustering=clusters, cluster_indices=cluster_indices,
                    representatives=si_representatives, fns=self.fns, queries=self.n_queries, prolog=self.prolog))

        while not self.finished_indicating:
            # this is to prevent cobras from continuing
            pass

        self.iteration += 1
