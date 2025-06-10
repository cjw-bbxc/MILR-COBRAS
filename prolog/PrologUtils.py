import os
from threading import Lock

from prolog.PrologMT import PrologMT
from prolog.SingleProlog import Singleton


@Singleton
class PrologUtils:

    def __init__(self):

        # 获取当前文件的路径
        current_path = os.path.dirname(__file__)

        self.path = str(current_path + '\ic.pl').replace('\\', '\\\\')
        # self.path = 'E:\\pycharm\\cobras\\prolog\\ic.pl'

        self.prolog = PrologMT()
        self.prolog.consult(self.path)
        self.lock = Lock()

    def add_must_link(self, x, y):
        with self.lock:
            x, y = self.change_type(x, y)
            querys = f"must_link({x}, {y}); must_link({y}, {x})"
            existing_facts = list(self.prolog.query(querys))
            if not existing_facts:
                relation = f"must_link({x}, {y})"
                self.prolog.assertz(relation)
                print(f'add must_link({x}-{y}) success')
            else:
                print('已存在')

    def add_cannot_link(self, x, y):
        with self.lock:
            x, y = self.change_type(x, y)
            querys = f"cannot_link({x}, {y}); cannot_link({y}, {x})"
            existing_facts = list(self.prolog.query(querys))
            if not existing_facts:
                relation = f"cannot_link({x}, {y})"
                self.prolog.assertz(relation)
                print(f'add cannot_link({x}-{y}) success')
            else:
                print('已存在')

    def valid_must_link(self, x):
        """
        查找两个项目是否应连接
        """
        x = self.change_type(x)
        relation = "valid_must_link(" + x + ", X)"
        result = list(self.prolog.query(relation))
        print(result)
        return result

    def valid_all_must_link(self):
        """
            查询所有的有效链接
        """
        result = list(self.prolog.query("valid_must_link(X, Y)"))
        # print(result)
        return result

    def conflict_link(self, x, y):
        """
        检查冲突，如果存在冲突，则删除这条规则。
            注意，需要删除1,2和2,1
        """
        x, y = self.change_type(x, y)
        relation = "conflict(X, Y)"
        list(self.prolog.query(relation))
        pass

    def conflict_all_link(self):
        """
            查询所有的冲突链接
        """
        result = list(self.prolog.query("conflict(X, Y)"))
        print(result)
        return result

    def change_type(self, x, y=None):
        x = str(x)
        if y is not None:
            y = str(y)
            return x, y
        else:
            return x

    def del_all_unused_facts(self, fns):
        """
            删除所有未使用的事实
        """
        # fns 存储所有的已经不需要的点
        print("must-link:", list(self.prolog.query("must_link(X, Y)")))
        print("cannot-link:", list(self.prolog.query("cannot_link(X, Y)")))

        for point in fns:
            # 查询包含该点的所有 must_link 实例
            must_query = f"must_link({point}, Y); must_link(X, {point})"
            must_links_to_remove = list(self.prolog.query(must_query))

            # 删除这些实例
            for link in must_links_to_remove:
                if 'X' in link and 'Y' in link:
                    self.prolog.retract(f"must_link({link['X']}, {link['Y']})")
                elif 'Y' in link:
                    self.prolog.retract(f"must_link({point}, {link['Y']})")
                elif 'X' in link:
                    self.prolog.retract(f"must_link({link['X']}, {point})")

            cannot_query = f"cannot_link({point}, Y); cannot_link(X, {point})"
            cannot_links_to_remove = list(self.prolog.query(cannot_query))

            # 删除这些实例
            for link in cannot_links_to_remove:
                if 'X' in link and 'Y' in link:
                    self.prolog.retract(f"cannot_link({link['X']}, {link['Y']})")
                elif 'Y' in link:
                    self.prolog.retract(f"cannot_link({point}, {link['Y']})")
                elif 'X' in link:
                    self.prolog.retract(f"cannot_link({link['X']}, {point})")

        print('删除-------------------------------')
        # 输出所有的prolog实例
        print("must-link:", list(self.prolog.query("must_link(X, Y)")))
        print("cannot-link:", list(self.prolog.query("cannot_link(X, Y)")))


def PrologInstance():
    # 返回单例 PrologUtils
    return PrologUtils()


if __name__ == '__main__':
    myprolog = PrologUtils()
    myprolog.add_must_link(1, 4)
    myprolog.add_must_link(1, 4)
    myprolog.add_must_link(4, 6)
    myprolog.add_must_link(6, 7)
    myprolog.add_must_link(7, 8)
    myprolog.add_must_link(8, 9)
    myprolog.add_cannot_link(1, 2)
    myprolog.add_cannot_link(1, 3)
    myprolog.add_cannot_link(1, 4)
    # myprolog.valid_must_link(1)
    # res = myprolog.valid_all_must_link()
    res = myprolog.conflict_all_link()
    print(res)
    print(len(res))
