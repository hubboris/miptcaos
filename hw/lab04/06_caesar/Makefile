CC = gcc
CFLAGS = -Wall -Wextra
TARGET = solution
SRCS = main.c caesar.c

.PHONY: all asan clean

all: $(TARGET)

$(TARGET): $(SRCS) caesar.h
	$(CC) $(CFLAGS) -o $@ $(SRCS)

# Сборка с санитайзерами (выход за границы памяти и переполнение int)
asan: $(SRCS) caesar.h
	$(CC) $(CFLAGS) -g -fsanitize=address,undefined -fno-sanitize-recover=all -o solution_asan $(SRCS)

clean:
	rm -f $(TARGET) solution_asan
