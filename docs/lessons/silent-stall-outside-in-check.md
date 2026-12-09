# A daemon that stalls silently needs a check from outside

## Problem

A site sat behind a tunnel daemon (the same applies to a reverse proxy, a VPN client or a queue worker). One evening the public address started timing out. On the machine, everything looked healthy: the site answered locally in a fraction of a second, the daemon's process was running and had been for weeks, the service manager showed it as active.

The daemon had **stalled without crashing**. Requests reached it and took many seconds to come out the other side. It had logged nothing. The service was configured to restart on failure, and from the service manager's point of view there was no failure: the process was alive.

## What we ruled out

- **The site itself.** It answered on its local port throughout.
- **DNS or routing changes.** The records were unchanged and requests were arriving at the daemon.
- **The transport protocol.** Switching the daemon's transport made no difference; that change was reverted.
- **A recent deploy.** Nothing on that machine had changed that day.

The site came back after the daemon was restarted. Nothing on the machine would ever have done that by itself.

## Fix

Restart-on-crash covers one failure: the process exits. A stall needs a check that travels **the same path a visitor does**.

A timer runs every minute and asks two questions:

1. Does the **public** address answer (a small static file, short timeout)?
2. Does the **local** port answer?

Only "public fails while local answers" points at the daemon. After three such failures in a row, restart the daemon, then stay quiet for ten minutes so a real outage upstream does not cause a restart loop.

```bash
#!/usr/bin/env bash
# watch.sh - run from a timer every 60 s
PUBLIC="https://www.example.com/robots.txt"; LOCAL="http://localhost:3000/robots.txt"
STATE=/var/lib/tunnel-watch; mkdir -p "$STATE"
fails=$(cat "$STATE/fails" 2>/dev/null || echo 0); last=$(cat "$STATE/restarted" 2>/dev/null || echo 0); now=$(date +%s)
if curl -fsS -m 8 -o /dev/null "$PUBLIC"; then echo 0 > "$STATE/fails"; exit 0; fi
curl -fsS -m 4 -o /dev/null "$LOCAL" || { echo "$(date -u +%FT%TZ) public AND local down: not the tunnel"; exit 0; }
fails=$((fails + 1)); echo "$fails" > "$STATE/fails"
if [ "$fails" -ge 3 ] && [ $((now - last)) -ge 600 ]; then
  echo "$(date -u +%FT%TZ) public down x$fails, local up: restarting the tunnel"
  systemctl restart tunnel.service && echo "$now" > "$STATE/restarted" && echo 0 > "$STATE/fails"
fi
```

- **Check from where the users are.** A check on the same machine through the public name still exercises the tunnel; an external monitor is better still, but it can only tell you, not restart anything.
- **Always pair it with the local check.** Otherwise a broken site restarts a healthy tunnel forever.
- **A cool-down and a log line** for every restart, so the restarts themselves are visible and countable.
- **One watcher per daemon.** Two of them restart each other's work.

## How we proved it

- Seen: the timer is active and its first runs logged zero failures and did nothing.
- The original stall is not something we can reproduce on demand. The watcher's rule matches the symptom we saw (public address failing while the local port answers); whether it catches the next real stall is still **reported**, not seen.
- Before trusting a watcher like this, test its two branches by hand: point the public check at an address that times out (it should restart once, then stay quiet for the cool-down), then make both checks fail (it should log and restart nothing).
