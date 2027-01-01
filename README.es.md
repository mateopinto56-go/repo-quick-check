![La página de GitHub de react/create-react-app, con 103 mil estrellas, y debajo lo que dice repo-quick-check, en inglés: aviso, 683 días sin cambios](docs/repo-quick-check.es.webp)

[English](README.md) | Español

# repo-quick-check: la salud de un repositorio de GitHub

**Comprueba si un repositorio de GitHub sigue mantenido antes de usarlo.** Una línea dice si es un fork (una copia hecha en GitHub) de otro con las mismas estrellas o más, si tiene licencia, si alguien sigue trabajando en él y si hay un indicio de estrellas falsas: demasiadas y demasiado pronto.

Pega esto en una terminal, en cualquier carpeta:

```sh
curl -fsSO https://mateopinto56-go.github.io/repo-quick-check/repo_quick_check.py &&
  python3 repo_quick_check.py react/create-react-app
```

Imprime la línea de la imagen, con las cifras de hoy. El aviso acierta: sus dueños [dejaron de recomendar Create React App en febrero de 2025](https://react.dev/blog/2025/02/14/sunsetting-create-react-app), y las estrellas no lo dicen.

Después pon el repositorio que quieras revisar: `OWNER/REPO` o su dirección. Es un solo archivo, `repo_quick_check.py`, que se queda en la carpeta; no instala nada y solo lee de GitHub y, sin token, solo ve datos públicos. Necesita Python 3.9 o posterior, que macOS trae con las herramientas de línea de comandos y casi todos los Linux ya tienen.

O [pruébalo en el navegador](https://mateopinto56-go.github.io/repo-quick-check/try/) (en inglés). Con [uv](https://docs.astral.sh/uv/), una versión fija: `uv run -q https://raw.githubusercontent.com/mateopinto56-go/repo-quick-check/v0.6.0/repo_quick_check.py OWNER/REPO`.

Para guardar una copia, clónalo:

```sh
git clone https://github.com/mateopinto56-go/repo-quick-check.git && cd repo-quick-check
```

```sh
python3 repo_quick_check.py https://github.com/psf/requests
python3 repo_quick_check.py some/abandoned-repo --json
```

La primera orden muestra una línea como esta, con las cifras del día en que la ejecutes:

```text
OK psf/requests · license Apache-2.0 · last push 2026-12-03 · issues+PRs 262 · stars 54878 · age 5774 d
```

Si hay avisos, la línea empieza por `WARN` y los pone al principio. Esto es un fork el día en que se hizo:

```text
WARN fork of psf/requests (55117 stars); too new to judge: created on 2026-12-31 · some/fork · license Apache-2.0 · last push 2026-12-31 · issues+PRs 0 · stars 0 · age 0 d
```

![Terminal: repo-quick-check dice OK de psf/requests y avisa de que atom/atom está archivado](docs/demo.gif)

`some/abandoned-repo`, `some/fork` (los dos, arriba) y `owner/repo` (abajo) son nombres de ejemplo: cámbialos por el repositorio que quieras revisar, escrito como `OWNER/REPO`, como URL de github.com o como dirección SSH (`git@github.com:OWNER/REPO.git`). Si GitHub no encuentra el repositorio, verás `FAIL ...: HTTP 404` (con `--json`, `{"repo": "OWNER/REPO", "error": "HTTP 404", "warnings": ["check failed: HTTP 404"]}`) y el código de salida será `1`.

## De qué avisa

Los mensajes del programa salen en inglés.

| Aviso | Cuándo sale |
| --- | --- |
| `fork of OWNER/REPO (N stars)` (fork de otro repositorio) | es un fork, y el original tiene las mismas estrellas o más, así que quizá buscas el original. Si pone `archived` detrás de las estrellas, el original está cerrado y puede que el trabajo siga en un fork |
| `unclear license` (licencia poco clara) | GitHub no encontró licencia, o hay una que no reconoce, como en curl, Node.js y PostgreSQL. El aviso dice cuál de las dos: sin licencia, [no puedes reutilizar el código](https://choosealicense.com/no-permission/); con una que GitHub no reconoce, léela |
| `archived` (archivado) | el dueño archivó el repositorio |
| `no push for N days` (N días sin cambios) | el último push fue hace más de un año |
| `no commit on BRANCH for N days` (N días sin commits en la rama principal) | hubo un push hace menos de un año, pero el último commit de la rama principal es más antiguo: GitHub cuenta los push a cualquier rama, también los de robots |
| `suspicious growth` (crecimiento sospechoso) | 500 estrellas o más en un repositorio con menos de 60 días |
| `too new to judge` (demasiado nuevo para juzgarlo) | creado en GitHub en los últimos 30 días, con menos de 500 estrellas |
| `little adoption` (poco uso) | menos de 10 estrellas pasados 30 días |

Un aviso es un motivo para mirar con más calma, no un veredicto. La herramienta lee el total actual de estrellas, no su historial, así que un salto repentino en un repositorio más antiguo no genera ningún aviso.

Un fork trae la licencia y los commits del original, y uno recién hecho enseña como suyo el último push del original, así que esos datos no dicen si alguien cuida el fork. Una copia subida como repositorio nuevo no da el aviso de fork, porque GitHub no sabe de dónde viene.

Con `--json`, `fork_of` es el repositorio del que salió el fork, o `null` si no es un fork. También está cuando el fork tiene más estrellas que el original, y entonces no hay aviso. En un fork de otro fork, es el que tiene más estrellas de los dos que nombra GitHub: aquel del que se hizo y el primero de todos.

La cifra `issues+PRs` es el campo `open_issues_count` de GitHub, que cuenta las pull requests abiertas como issues.

## Códigos de salida

`0` todo bien, `1` avisos o fallo (red, error HTTP, entrada no válida), `2` error de uso. Sirven para scripts y CI:

```sh
python3 repo_quick_check.py owner/repo || echo "review before adopting"
```

Con `--json`, si el fallo es que la entrada no es un repositorio de GitHub, `repo` vale `null`. Los errores de uso (código `2`) muestran la ayuda como texto normal, también con `--json`.

## Límite de peticiones

Cada comprobación hace dos llamadas. GitHub limita las llamadas a su API sin autenticar a 60 por hora. Para subir el límite, exporta `GITHUB_TOKEN` (o `GH_TOKEN`, la variable que lee la CLI de GitHub). Si están las dos, se usa `GITHUB_TOKEN`. Al token le basta con acceso público de lectura.

## Pruebas

```sh
python3 -m unittest discover -s tests
```

## Licencia

MIT

---

¿Lo quieres montado en tu equipo o negocio? → [Lo instalamos por ti](https://github.com/mateopinto56-go/agent-ops-toolkit/blob/main/docs/lo-instalamos.md?utm_source=github&utm_medium=readme&utm_campaign=repo-quick-check)
