from streamlit.testing.v1 import AppTest
a=AppTest.from_file("app.py",default_timeout=90).run()
def go(path):
    a.switch_page("pages/"+path+".py").run()
    assert not a.exception
def click(label):
    next(b for b in a.button if b.label==label).click().run()
    assert not a.exception
go("4_Recommendations")
click("Save favorite")
click("Save favorite")
go("9_Saved_Courses")
assert any(b.label=="Compare these courses" for b in a.button)
go("8_Compare_Courses")
assert len(a.table)==1
go("5_Resolution_Planner")
click("Track this resolution")
go("7_Resolution_Tracker")
a.checkbox[0].check().run()
go("5_Resolution_Planner")
assert a.checkbox[1].value
print("Saved courses, comparison and tracker sync passed")
