"""Write the build footer for the user guide and the API docs.

Used by the `docs` job in ci.yml, before mdbook build and pdoc. Both
footers carry the status dashboard's "Generated <time> from <branch> at
commit <sha>" line. The user guide reads its values from a JavaScript
file. The API docs include an HTML snippet in their pdoc template. The
committed versions of both files are placeholders that read "Local
build."
"""

import argparse
import html
import json


def build_info_js(*, repository, ref_name, sha, timestamp):
    """Return the user guide's build_info.js, which build_footer.js reads."""
    info = {
        "repository": repository,
        "ref_name": ref_name,
        "sha": sha,
        "timestamp": timestamp,
    }
    return "window.dictkBuild = " + json.dumps(info) + ";\n"


def build_footer_html(*, repository, ref_name, sha, timestamp):
    """Return the API docs' footer snippet, which module.html.jinja2 includes."""
    url = f"https://github.com/{repository}/commit/{sha}"
    return (
        '<footer class="build-footer">'
        f"Generated {html.escape(timestamp)} from <code>{html.escape(ref_name)}</code>"
        f' at commit <a href="{html.escape(url)}"><code>{html.escape(sha[:8])}</code></a>.'
        "</footer>\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repository",
        required=True,
        help="str, required: owner/name, e.g. hovey/dictk",
    )
    parser.add_argument("--ref-name", required=True, help="str, required: branch name")
    parser.add_argument("--sha", required=True, help="str, required: full commit SHA")
    parser.add_argument(
        "--timestamp", required=True, help="str, required: build time, in UTC"
    )
    parser.add_argument(
        "--js-output", required=True, help="str, required: path to write build_info.js"
    )
    parser.add_argument(
        "--html-output",
        required=True,
        help="str, required: path to write the pdoc footer snippet",
    )
    args = parser.parse_args()

    values = {
        "repository": args.repository,
        "ref_name": args.ref_name,
        "sha": args.sha,
        "timestamp": args.timestamp,
    }
    with open(args.js_output, "w", encoding="utf-8") as f:
        f.write(build_info_js(**values))
    with open(args.html_output, "w", encoding="utf-8") as f:
        f.write(build_footer_html(**values))


if __name__ == "__main__":
    main()
