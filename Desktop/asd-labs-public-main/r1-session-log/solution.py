import sys


class Stack:
    def __init__(self):
        self.top_node = None

    def push(self, value):
        self.top_node = (value, self.top_node)

    def pop(self):
        if self.top_node is None:
            raise IndexError("pop from empty stack")

        value = self.top_node[0]
        self.top_node = self.top_node[1]
        return value

    def top(self):
        if self.top_node is None:
            raise IndexError("top from empty stack")

        return self.top_node[0]

    def empty(self):
        return self.top_node is None

    def __iter__(self):
        node = self.top_node
        while node is not None:
            yield node[0]
            node = node[1]


def parse_event(line, expected):
    line = line.strip()
    if not line:
        return None

    data = line.split()
    if len(data) not in (2, 3):
        return None

    event = data[0]
    user = data[1]

    if event not in ("LOGIN", "LOGOUT"):
        return None

    if len(data) == 2:
        if expected == 3:
            return None
        return event, user, None, 2

    if expected == 2:
        return None

    if not data[2].isdigit() or not data[2].isascii():
        return None

    time = int(data[2])
    return event, user, time, 3


class Analyzer:
    def __init__(self):
        self.stacks = {}
        self.expected = None

        self.sessions = 0
        self.errors = []

        self.active = 0
        self.peak = 0
        self.peak_line = 0

        self.time_sum = 0
        self.time_count = 0

    def login(self, user, line, time):
        if user not in self.stacks:
            self.stacks[user] = Stack()

        self.stacks[user].push((user, line, time))

        self.active += 1
        if self.active > self.peak:
            self.peak = self.active
            self.peak_line = line

    def logout(self, user, line, time):
        stack = self.stacks.get(user)

        if stack is None or stack.empty():
            self.errors.append((line, "logout_without_login"))
            return

        record = stack.pop()
        self.sessions += 1
        self.active -= 1

        open_time = record[2]
        if open_time is not None and time is not None:
            self.time_sum += time - open_time
            self.time_count += 1

    def process_line(self, line, line_num):
        if line.strip() == "":
            return

        event = parse_event(line, self.expected)
        if event is None:
            self.errors.append((line_num, "bad_event"))
            return

        kind, user, time, count = event

        if self.expected is None:
            self.expected = count
        elif count != self.expected:
            self.errors.append((line_num, "bad_event"))
            return

        if kind == "LOGIN":
            self.login(user, line_num, time)
        else:
            self.logout(user, line_num, time)

    def finalize(self):
        opened = []
        for stack in self.stacks.values():
            for record in stack:
                opened.append(record)

        opened.sort(key=lambda record: record[1])
        for record in opened:
            self.errors.append((record[1], "session_not_closed"))

    def write_result(self, output_file, show_stats):
        with open(output_file, "w", encoding="utf-8") as file:
            for line, error in self.errors:
                file.write(f"ERROR {line} {error}\n")

            file.write(f"SESSIONS {self.sessions}\n")

        if show_stats and self.peak > 0:
            print(
                f"# stats: peak_concurrent={self.peak} at line={self.peak_line}",
                file=sys.stderr
            )

        if show_stats and self.time_count > 0:
            avg = self.time_sum / self.time_count
            print(f"# stats: avg_duration={avg:.3f}", file=sys.stderr)


def main():
    args = sys.argv[1:]

    show_stats = "--stats" in args
    args = [arg for arg in args if arg != "--stats"]

    args = [arg for arg in args if arg != "--per-user"]

    if len(args) != 2:
        print("Usage: solution.py input.txt output.txt", file=sys.stderr)
        return 2

    input_file, output_file = args
    analyzer = Analyzer()

    with open(input_file, "r", encoding="utf-8-sig", errors="replace") as file:
        for line_num, line in enumerate(file, start=1):
            analyzer.process_line(line, line_num)

    analyzer.finalize()
    analyzer.write_result(output_file, show_stats)
    return 0


if __name__ == "__main__":
    sys.exit(main())
