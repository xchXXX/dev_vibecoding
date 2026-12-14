"""命令行入口。"""
import sys

from tasks import add_task, done_count


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    tasks = []
    if argv and argv[0] == "add" and len(argv) > 1:
        tasks = add_task(tasks, " ".join(argv[1:]))
        print(f"已添加：{tasks[-1]['title']}")
    else:
        print(f"任务数：{len(tasks)}，已完成：{done_count(tasks)}")


if __name__ == "__main__":
    main()
