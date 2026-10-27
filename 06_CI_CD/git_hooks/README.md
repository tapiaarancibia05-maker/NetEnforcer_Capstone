# Git hooks del equipo

Instalar el hook que elimina trailers `Co-authored-by: Cursor`:

```bash
cp 06_CI_CD/git_hooks/commit-msg .git/hooks/commit-msg
chmod +x .git/hooks/commit-msg
```

En Windows (Git Bash): igual. Cursor Settings → Agent/Git → Attribution: OFF.
