CC = gcc
CFLAGS = -Wall -Wextra
TARGET = solution
SRCS = main.c str_to_int.c

.PHONY: all asan clean

all: $(TARGET)

$(TARGET): $(SRCS) str_to_int.h
	$(CC) $(CFLAGS) -o $@ $(SRCS)

# Сборка с санитайзерами (выход за границы памяти и переполнение int)
asan: $(SRCS) str_to_int.h
	$(CC) $(CFLAGS) -g -fsanitize=address,undefined -fno-sanitize-recover=all -o solution_asan $(SRCS)

clean:
	rm -f $(TARGET) solution_asan
