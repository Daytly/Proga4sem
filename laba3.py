# 9	Время (три числа): часы, минуты, секунды. После 23:59:59 – 0:00:00
# Вычислить количество секунд в указанном времени
# Увеличить время на 5 секунд

class Time:
    def __init__(self, hour: int, minute: int, second: int):
        if hour < 0 or hour > 23:
            raise ValueError("Hour is out of range")
        if minute < 0 or minute > 59:
            raise ValueError("Minute is out of range")
        if second < 0 or second > 59:
            raise ValueError("Second is out of range")

        self.hour = hour
        self.minute = minute
        self.second = second

    def f1(self) -> int:
        return self.hour * 3600 + self.minute * 60 + self.second

    def f2(self):
        s = self.second + 5
        self.second = s % 60

        m = self.minute + s // 60
        self.minute = m % 60

        self.hour = (self.hour + (m // 60)) % 24

    def __str__(self) -> str:
        return f"{self.hour:02}:{self.minute:02}:{self.second:02}"


time1 = Time(0, 0, 0)
time2 = Time(15, 45, 45)

try:
    _input = input("Введите время в формате(HH:MM:SS): ")
    if len(_input) != 8:
        raise ValueError("Format error")
    time3 = Time(*map(int, _input.split(":", maxsplit=2)))
except ValueError as e:
    print("Ошибка ввода:", e)
    exit(1)

print("До:", time1)
time1.f2()
print("После: ", time1)

print("До:", time2)
time2.f2()
print("После: ", time2)

print("До:", time3)
time3.f2()
print("После: ", time3)

print("Секунд: ", time1.f1())
print("Секунд: ", time2.f1())
print("Секунд: ", time3.f1())



