How to build

Write the controller in controller.c, in this folder. Then

  ./build.sh

compiles it with gcc and the warnings the lab builds with (-std=gnu11 -O2 -Wall -Wextra -Werror), using the headers
in include/. It is a compile check on Linux (the object goes to out/); the lab builds the same file for QNX 8.0 with
qcc and the same flags.
