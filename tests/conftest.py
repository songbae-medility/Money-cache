from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture()
def mock_html_file(tmp_path: Path) -> Path:
    html_path = tmp_path / "reward.html"
    html_path.write_text(
        """
        <html>
          <body>
            <div id="status">광고를 시청 중입니다</div>
            <button id="claim">포인트 받기</button>
          </body>
        </html>
        """.strip(),
        encoding="utf-8",
    )
    return html_path

