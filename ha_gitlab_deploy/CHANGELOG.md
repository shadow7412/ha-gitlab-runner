# 0.1.2

- Leave the optional clone URL unset by default, as required by Home Assistant Supervisor, so it remains genuinely optional.

# 0.1.1

- Optional native GitLab Runner clone_url to route repository checkout through an alternate base URL. Blank retains normal GitLab behavior; changing this option preserves runner registration and rotated credentials.

# 0.1.0

- Initial trusted GitLab Runner shell executor app.
- Persistent GitLab registration, ordinary Home Assistant config mount, and deployment utilities.
