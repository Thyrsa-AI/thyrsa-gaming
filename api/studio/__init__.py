"""Thyrsa Gaming studio backend: the pure rules (no database, no network, standard library only).

  liveops   remote config + flags (overrides, percentage rollout), version pins, maintenance, kill switch, announcements, ETag
  checks    build check runs: verdict, speed per view, thumbnail, compare two builds by camera name
  monitor   build health trend, frame-time regression, pipeline freshness, API health, alert rules, retention plan (to trash)
  players   game key and session tokens, save rules and the revision check, input cleaners, rate-limit buckets
  assets    asset catalogue contract (versions, tags, duplicates, where-used) and map snapshots (validate, diff)

Every function takes plain dicts and lists and returns plain values, so the same rules can sit behind any server or be ported to
any language. api/studio_server.py is a small reference server built on them. Docs: docs/08-studio-backend.md.
"""
