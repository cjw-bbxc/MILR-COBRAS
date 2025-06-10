# import numpy as np
# import cv2
# from keras.models import load_model
# import cv2
# import numpy as np
# from skimage.feature import greycomatrix, greycoprops
#
#
# # 分割
# def segment_image(image_path, model_path):
#     # 加载预训练的U-Net模型
#     model = load_model('unet_model.h5')
#
#     # 读取并预处理图像
#     image = cv2.imread('medical_image.png')  # 加载医学图像
#     image_resized = cv2.resize(image, (256, 256))  # 调整大小
#     image_normalized = image_resized / 255.0  # 归一化
#
#     # 进行分割预测
#     segmentation_result = model.predict(image_normalized.reshape(1, 256, 256, 3))
#     segmentation_result = (segmentation_result > 0.5).astype(int)  # 二值化
#
#     # 显示分割结果
#     cv2.imshow("Segmented Image", segmentation_result[0])
#     cv2.waitKey(0)
#     cv2.destroyAllWindows()
#
#     # 计算病灶区域的面积
#     area = cv2.countNonZero(segmentation_result[0])
#
#     # 查找轮廓并计算周长
#     contours, _ = cv2.findContours(segmentation_result[0], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
#     perimeter = cv2.arcLength(contours[0], True)
#
#     # 计算圆度 (Circularity = 4 * pi * 面积 / 周长^2)
#     circularity = (4 * np.pi * area) / (perimeter ** 2)
#
#     # 计算病灶区域的平均密度
#     mean_density = np.mean(image_resized[segmentation_result[0] == 1])
#
#     # 计算纹理特征
#     glcm = greycomatrix(segmentation_result[0], distances=[1], angles=[0], levels=256, symmetric=True, normed=True)
#     contrast = greycoprops(glcm, 'contrast')[0, 0]
#     homogeneity = greycoprops(glcm, 'homogeneity')[0, 0]
#
#     # 打印特征
#     print(f"Area: {area} pixels")
#     print(f"Perimeter: {perimeter} pixels")
#     print(f"Circularity: {circularity}")
#     print(f"Mean Density: {mean_density}")
#     print(f"Contrast: {contrast}")
#     print(f"Homogeneity: {homogeneity}")
#
#
# def jiehe():
#     # 假设你已经实现了COBRAS聚类系统的初步结果
#     # 以下为简化的约束生成代码，结合用户反馈与Prolog推理
#
#     from pyswip import Prolog
#
#     # 初始化Prolog引擎
#     prolog = Prolog()
#     prolog.consult('rules.pl')  # 加载Prolog规则文件
#
#     # 示例：用户指定A和B must-link，C和D cannot-link
#     user_feedback = [('A', 'B', 'must_link'), ('C', 'D', 'cannot_link')]
#
#     # 遍历用户反馈并将约束传递给Prolog推理引擎
#     for feedback in user_feedback:
#         X, Y, constraint = feedback
#         if constraint == 'must_link':
#             prolog.assertz(f"must_link({X},{Y})")
#         elif constraint == 'cannot_link':
#             prolog.assertz(f"cannot_link({X},{Y})")
#
#     # 使用Prolog进行自动推理并生成更多的约束
#     results = list(prolog.query("must_link(A, B); cannot_link(A, B)"))
#
#     # 打印推理结果
#     for result in results:
#         print(result)
