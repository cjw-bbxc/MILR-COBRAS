import os, sys
from datetime import timedelta
from threading import Thread, Timer
from bokeh.layouts import column, row
from bokeh.models import Button
from bokeh.plotting import curdoc, figure
from bokeh.models.widgets import Div
from functools import partial
from PIL import Image
from pathlib import Path

try:
    import datashader
except ImportError:
    datashader = None
    print("\n\nThe datashader package needs to be installed from source to use the GUI:\n"
          "$ pip install git+ssh://git@github.com/bokeh/datashader.git@0.6.5#egg=datashader-0.6.5\n\n")
if datashader is None:
    sys.exit(1)

# 将当前工作目录添加到sys.path中，以确保能够导入当前目录的模块
sys.path.append(os.getcwd())
sys.path.append(r"E:\Pycharm\cobras\gitlab\cobras")
print("current path", os.getcwd())
from cobras_ts.querier.visualquerier_images import VisualImageQuerier
from cobras_ts.cobras_kmeans import COBRAS_kmeans
from cobras_ts.cli.cli import create_parser, prepare_data, prepare_clusterer
import cobras_ts.cli.image_to_feature_vec as image_to_feature_vec

import random
import numpy as np
import sys
import shutil


# 通信函数，用于告知GUI用户是否接受了查询结果
def communicate_query_result(query_result):
    global querier
    querier.query_result = query_result
    querier.query_answered = True


# 设置Bokeh文档标题
curdoc().title = "COBRAS"

# 显示加载中的信息
loading = Div(text="""<h3>Loading...<h3>""", width=100, height=165)


# 处理"Must-Link"按钮点击事件的回调函数
def mustlink_callback():
    global query_answered
    global querier
    global layout
    global button_ml
    global button_cl

    # button_ml.disabled = True
    # button_cl.disabled = True

    layout.children[2] = loading

    t = Timer(0.1, partial(communicate_query_result, query_result=True))
    t.start()
    # querier.query_answered = True
    # querier.query_result = True


# 处理"Cannot-Link"按钮点击事件的回调函数
def cannotlink_callback():
    global query_answered
    global querier
    global layout

    layout.children[2] = loading

    # button_ml.disabled = True
    # button_cl.disabled = True

    t = Timer(0.1, partial(communicate_query_result, query_result=False))
    t.start()

    # querier.query_answered = True
    # querier.query_result = False


# 创建"Must-Link"按钮
button_ml = Button(label="Yes (must-link)", button_type="success")
button_ml.on_click(mustlink_callback)

# 创建"Cannot-Link"按钮
button_cl = Button(label="No (cannot-link)", button_type="warning")
button_cl.on_click(cannotlink_callback)

# 设置随机数种子
random.seed(123)
np.random.seed(123)

query_answered = False

# 将命令行参数转为列表
sys.argv = sys.argv[1].split(' ')

# 创建命令行解析器
parser = create_parser()
args = parser.parse_args(None)

# 从图像目录中提取图像特征
fns, features = image_to_feature_vec.convert_img_to_feature_vec(vars(args)['inputs'][0])

# 将 fns 和 features 分别保存到'fns.txt'和'features.txt'文件中
np.savetxt(str(Path(__file__).parent.parent.parent.parent) + '/out/fns.txt', fns, fmt='%s')
np.savetxt(str(Path(__file__).parent.parent.parent.parent) + '/out/features.txt', features, fmt='%.18f')

# 分别读取 fns 和features 文件
fns = np.loadtxt(str(Path(__file__).parent.parent.parent.parent) + '/out/fns.txt',
                  dtype=str)
features = np.loadtxt(str(Path(__file__).parent.parent.parent.parent) + '/out/features.txt')


# 先删除数据的临时目录

if os.path.exists(str(Path(__file__).parent) + '/static/to_cluster/'):
    shutil.rmtree(str(Path(__file__).parent) + '/static/to_cluster/')
    print('delete to_cluster')

# 如果目标目录不存在，创建目标目录
if not os.path.exists(str(Path(__file__).parent) + '/static/to_cluster/'):
    os.makedirs(str(Path(__file__).parent) + '/static/to_cluster/')
    print('make dir to_cluster')

# 复制图像文件到静态目录
for fn in fns:
    print("copying file " + fn)
    shutil.copyfile(fn, str(Path(__file__).parent) + '/static/to_cluster/' + fn.split('/')[-1])

# 获取Bokeh文档对象
doc = curdoc()

# 打开第一张图像，获取图像大小
first_image = Image.open(fns[0]).convert('RGBA')
xdim, ydim = first_image.size

# 创建空图像数组
img = np.empty((ydim, xdim), dtype=np.uint32)
view = img.view(dtype=np.uint8).reshape((ydim, xdim, 4))
# 将 RGBA 图像复制到视图中，翻转它，使其正面朝上，原点位于左下角
view[:, :, :] = np.flipud(np.asarray(first_image))

# 创建Bokeh图形对象
topdiv = Div(text="<h1> COBRAS <br>  iteration:  1 <br> # queries answered: 0 </h1>", css_classes=['top_title_div'],
             width=500, height=100)
div = Div(text="<h2> The full dataset </h2>", css_classes=['title_div'], width=200, height=100)
div2 = Div(text="<h2> Should these two instances be in the same cluster? </h2>", css_classes=['title_div'],
           width=500, height=20, name='wopwopwop')

div3 = Div(text="<h2> The (intermediate) clustering </h2>", css_classes=['title_div'],
           width=500, height=100)
div4 = Div(text="", width=500, height=100)

ts1 = figure(x_axis_type="datetime", plot_width=250, plot_height=180, toolbar_location=None)  # placeholders
ts2 = figure(x_axis_type="datetime", plot_width=250, plot_height=180, toolbar_location=None)

q1 = Div(text="<img width=150 height=150  src='webapp_images/static/to_cluster/" + fns[2].split('/')[-1] + "'>")
q2 = Div(text="<img width=150 height=150 src='webapp_images/static/to_cluster/" + fns[3].split('/')[-1] + "'>")

empty_div = Div(text="")

# 创建Bokeh布局
layout = column(topdiv, div2, row(q1, q2), column(button_ml, button_cl))

# 打印布局结构
# print("\n\n\n\n\n\n")
print('每一类的个数', len(layout.children))

# 将布局添加到Bokeh文档
curdoc().add_root(layout)

# 创建可视查询对象和COBRAS聚类器
querier = VisualImageQuerier(features, curdoc(), layout, fns, button_ml, button_cl)
# BUG 最大询问次数
clusterer = COBRAS_kmeans(features, querier, 10000000)


# 创建用于阻塞任务的线程
def blocking_task():
    clusterer.cluster()


thread = Thread(target=blocking_task)
thread.start()
