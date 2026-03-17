from __future__ import annotations

import re
import unittest
from pathlib import Path

import HtmlTestRunner


_JB_RELOAD_SNIPPET = re.compile(
    r"<script>\s*\(function\(\)\s*\{.*?/jb-server-page\?.*?\}\s*\}\s*;\s*\}\s*\}\s*\};\s*\}\)\(\);\s*</script>",
    re.DOTALL,
)

_STRIPPER_MARKER = "<!-- injected-script-stripper -->"
_STRIPPER_SCRIPT = (
    _STRIPPER_MARKER
    + """
<script>
  (function () {
    function shouldRemoveText(s) {
      return (
        typeof s === 'string' &&
        (s.indexOf('jb-server-page') !== -1 ||
         s.indexOf('jbUpdateLinksId') !== -1 ||
         s.indexOf('new WebSocket(') !== -1)
      );
    }

    function removeInjectedTextNodes(root) {
      var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
      var nodes = [];
      while (walker.nextNode()) nodes.push(walker.currentNode);
      for (var i = 0; i < nodes.length; i++) {
        var n = nodes[i];
        if (shouldRemoveText(n.nodeValue)) {
          if (n.parentNode) n.parentNode.removeChild(n);
        }
      }
    }

    function removeInjectedScripts() {
      var scripts = document.getElementsByTagName('script');
      for (var i = scripts.length - 1; i >= 0; i--) {
        var s = scripts[i];
        var t = s.textContent || '';
        if (shouldRemoveText(t)) {
          s.parentNode && s.parentNode.removeChild(s);
        }
      }
    }

    try {
      removeInjectedScripts();
      removeInjectedTextNodes(document.body || document.documentElement);
    } catch (e) {}
  })();
</script>
"""
)


def _strip_injected_reload_js(html_path: Path) -> None:
    try:
        text = html_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return

    changed = False

    # 1) 若文件内容里已经被写入了 jb-server-page 的 <script>，直接删除
    if "jb-server-page" in text:
        cleaned = _JB_RELOAD_SNIPPET.sub("", text)
        if cleaned != text:
            text = cleaned
            changed = True

    # 2) 无论是否存在注入内容，都插入“运行时清理器”，避免预览工具把脚本当纯文本显示在底部
    if _STRIPPER_MARKER not in text:
        if "</body>" in text:
            text = text.replace("</body>", _STRIPPER_SCRIPT + "\n</body>")
        else:
            text = text + "\n" + _STRIPPER_SCRIPT
        changed = True

    if changed:
        try:
            html_path.write_text(text, encoding="utf-8")
        except OSError:
            return


def main() -> int:
    reports_dir = Path("reports") / "html"
    reports_dir.mkdir(parents=True, exist_ok=True)

    suite = unittest.defaultTestLoader.discover(".", pattern="test_sonic_api.py")
    runner = HtmlTestRunner.HTMLTestRunner(
        output=str(reports_dir),
        report_title="Sonic API Test Report",
        descriptions=True,
        verbosity=2,
        combine_reports=True,
        add_timestamp=False,
    )
    result = runner.run(suite)

    for html_path in reports_dir.glob("*.html"):
        _strip_injected_reload_js(html_path)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())

