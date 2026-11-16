test:
    make test

polish:
    make lint && make format

clean:
    make clean

build:
    make install

doc:
    make docs

ci: polish test
