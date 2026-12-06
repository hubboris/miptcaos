CC = gcc
TARGET = solution
COMMON = ../common
OBJS = solution.o simpleio_x86_64.o

.PHONY: all clean

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CC) $(LDFLAGS) -o $@ $^

solution.o: solution.s
	$(CC) $(ASFLAGS) -c -o $@ $<

simpleio_x86_64.o: $(COMMON)/simpleio_x86_64.S
	$(CC) $(ASFLAGS) -c -o $@ $<

clean:
	rm -f $(TARGET) $(OBJS)
