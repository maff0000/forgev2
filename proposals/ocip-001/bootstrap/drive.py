"""Run a command on a fresh pseudo-terminal, as an operator would, answering named prompts in order."""
import os, pty, select, sys, time

args = sys.argv[1:]
cut = args.index("--")
steps = [tuple(part.encode() for part in item.split("=>", 1)) for item in args[:cut]]
command = args[cut + 1:]
pid, fd = pty.fork()
if pid == 0:
    os.write(1, b"OPERATOR_TTY=" + os.ttyname(0).encode() + b"\n")
    os.execvp(command[0], command)
seen, pending, deadline = b"", b"", time.time() + 300
while time.time() < deadline:
    if select.select([fd], [], [], 1)[0]:
        try:
            data = os.read(fd, 4096)
        except OSError:
            break
        if not data:
            break
        seen += data
        pending += data
        while steps and steps[0][0] in pending:
            prompt, reply = steps.pop(0)
            pending = pending.split(prompt, 1)[1]
            time.sleep(0.4)
            os.write(fd, reply + b"\n")
else:
    os.kill(pid, 9)
    seen += b"\nDRIVER: timed out\n"
_, status = os.waitpid(pid, 0)
sys.stdout.write(seen.decode(errors="replace").replace("\r", ""))
if steps:
    print("DRIVER: prompts never seen:", [s[0].decode() for s in steps])
    sys.exit(90)
sys.exit(os.waitstatus_to_exitcode(status))
