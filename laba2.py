# После каждого пробела вставить точку

_input = []
try:
    with open("input.txt") as f:
        for line in f.readlines():
            _input.append(line.replace(" ", ' .'))
except FileNotFoundError:
    print("File not found")
    exit(1)

with open("output.txt", "w") as f:
    f.writelines(_input)
