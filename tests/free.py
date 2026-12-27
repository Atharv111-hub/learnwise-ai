from tests.signed import signed_app
from streamlit.testing.v1 import AppTest
a=signed_app()
assert not a.exception
d=a.session_state["view"]
assert d.fee.value_counts().to_dict()=={"Free":8,"Unknown":643,"Paid":3586}
a.switch_page("pages/4_Recommendations.py").run()
a.number_input[0].set_value(0)
a.checkbox[0].check()
next(b for b in a.button if b.label=="Find courses").click().run()
assert not a.exception and any("CS50" in h.value for h in a.subheader)
a.switch_page("pages/10_Free_Courses.py").run()
assert not a.exception
a.radio[0].set_value("Udemy archive").run()
assert not a.exception and len(a.subheader)==10
a.switch_page("pages/5_Resolution_Planner.py").run()
a.number_input[-1].set_value(10).run()
assert not a.exception and any(b.label=="Track this resolution" for b in a.button)
print("Free catalog, zero budget + certificate, archive and roadmap passed")
