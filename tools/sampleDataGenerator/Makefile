# Build for sampleDataGenerator

.PHONY:
all: sampleDataGenerator

.PHONY:
run: sampleDataGenerator
	./sampleDataGenerator 100000

.PHONY:
clean:
	@rm -f names.o sampleDataGenerator.o sampleDataGenerator output.csv

names.o : names.cpp names.hpp
	g++ -c names.cpp

sampleDataGenerator.o : sampleDataGenerator.cpp
	g++ -c sampleDataGenerator.cpp

sampleDataGenerator : sampleDataGenerator.o names.o
	g++ sampleDataGenerator.o names.o -o sampleDataGenerator
