set pagination off
set confirm off
target remote | exec env TMPDIR=~/s01-scratch/runs/G-Snautoq/tmp /usr/bin/qemu-system-x86_64 -smp 1 -m 1G -accel tcg -cpu max -icount shift=auto\,rr=replay\,rrfile=~/s01-scratch/runs/Snautoq/replay.bin\,rrsnapshot=init -drive file=~/s01-scratch/runs/G-Snautoq/overlay.qcow2\,format=qcow2\,if=none\,id=img-direct -drive driver=blkreplay\,if=none\,image=img-direct\,id=img-blkreplay -device ide-hd\,drive=img-blkreplay -kernel ~/s01-scratch/image/ifs.bin -nic none -no-reboot -pidfile ~/s01-scratch/runs/G-Snautoq/qemu.pid -object rng-random\,filename=/dev/urandom\,id=rng0 -device virtio-rng-pci\,rng=rng0 -display none -serial file:~/s01-scratch/runs/G-Snautoq/serial.raw.log -monitor none -gdb stdio -S
echo == connected\n
monitor info replay
break *0x5972ec0880 if *(unsigned long long *)$pc == 0x56415741e5894855
continue
echo == hit 1\n
info registers rip
x/16xb $pc
monitor info replay
continue
echo == hit 2\n
info registers rip
x/16xb $pc
monitor info replay
reverse-continue
echo == after reverse-continue\n
info registers rip
x/16xb $pc
monitor info replay
monitor quit
