from streamlit.testing.v1 import AppTest
from pathlib import Path

for page in ["app.py"] + sorted(map(str, Path("pages").glob("*.py"))):
    a = AppTest.from_file("app.py", default_timeout=40).run()
    if page != "app.py":
        a.switch_page(page).run()
    print(page, [t.value for t in a.title], len(a.exception), flush=True)
    assert not a.exception
    if "4_Recommendations" in page:
        next(b for b in a.button if b.label == "Save favorite").click().run()
        assert any(b.label == "Remove favorite" for b in a.button)
    if "5_Resolution" in page:
        assert len(a.checkbox) == 5
        a.checkbox[1].check().run()
        assert a.checkbox[1].value
    if page != "app.py":
        next(b for b in a.selectbox if b.label == "Catalog snapshot").select(
            "Web archive"
        ).run()
        assert not a.exception
