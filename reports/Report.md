## New Year Learning Resolution & Course Intelligence
### Abstract and decision
A learner needs a credible course and enough time to use it. This project compares two public catalog samples, ranks courses from a questionnaire and converts one eligible course into weekly lessons and practice. Start with the target skill and time budget. Confirm teaching language, current price and syllabus before enrolling.

### What the catalogs show
The programming sample contains 4,229 courses. The 4,208 reported counts sum to 32,183,757 enrollments. The mean of 3,702 valid course ratings is 4.45 out of five. Machine Learning A-Z leads by enrollment. The Analytics page and EDA notebook list all ten leaders.

* Machine Learning leads primary categories with 10,306,748 enrollments. Python appears in 1,266 courses accounting for 15,239,977 enrollments. Skill totals overlap. A Python foundations track is a sensible starting point for learners interested in these offerings. The data cannot establish employer demand or growth in generative AI.
* All-level courses account for 18,053,493 enrollments versus 8,545,082 for beginner courses. Make prerequisites easy to inspect even for courses labeled All.
* Stepik averages 4.69 stars versus 4.33 for Udemy. Different subject mixes and missing ratings prevent a platform quality verdict. Price and rating have weak Spearman associations in opposite directions, +0.19 on Stepik and −0.21 on Udemy. On 774 Udemy duration matches, duration and enrollment have a weak positive association of +0.20. These comparisons cannot establish cause.
* Among courses with 100 or more reviews, SQL for everybody. Junior on Stepik and 2025 Data Visualization in Tableau & Python on Udemy lead their respective rating-to-price lists. This simple measure rewards low prices and ignores learning outcomes.
* The separate web archive has 133 free courses with 2,382,741 enrollments and 1,066 paid courses with 5,554,546. Median enrollment is 8,415 free versus 2,045 paid. Consider free entry modules and test conversion directly. Course age, promotion and availability confound preference. Never add these totals to the programming snapshot.
* No dated enrollment events establish New Year seasonality. Collect monthly registrations and active catalog size over multiple years before comparing January with adjacent months.

### Methods and validation
Provider IDs identify repeated listings within a sample. Three malformed Stepik records are excluded. Missing counts remain missing. Zero ratings are treated as unrated. Ordered English and Russian keyword rules prioritize title matches for a single category. Multi-label tags also search descriptions. Ambiguous terms and incomplete translations can misclassify courses.

K-Means on 400 seeded synthetic profiles reaches its best silhouette at four clusters (0.419, Davies–Bouldin 1.063). Inertia falls from 792 to 583 to 542 at k = 3, 4 and 5. The smaller improvement after four supports the choice. Modal goals and median hours suggest explorers (3 hours), certification seekers (6), specialists (9) and career changers (12). The generator deliberately introduces structure. These personas demonstrate the method only.

Across 18 fixed topic queries at ten results each, content ranking covers 170 of 4,229 courses (4.02%) versus 10 (0.24%) for popularity. Mean pairwise cosine distance falls from 0.946 to 0.805. More topics receive distinct suggestions at the cost of within-list variety. Tag overlap is a circular diagnostic because tags enter ranking. It cannot validate relevance.

No learner-course outcomes support collaborative filtering, Precision@10, Recall@10, NDCG or MAP. Next collect consented saves, enrollments and completions with timestamps, hold out future interactions per learner, compare against popularity and audit results by language and available budget. Add verified currencies, refreshed durations and prerequisite mappings before expanding the planner.
