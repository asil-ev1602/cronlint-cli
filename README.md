# cronlint-cli

Lint five-field crontab lines for invalid fields and schedules that collide
inside a scan window.

```
python -m cronlint.cli crontab.txt --window 60
```
