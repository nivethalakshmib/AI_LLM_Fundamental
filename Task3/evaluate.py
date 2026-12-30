import json
from pathlib import Path
from task3 import evaluate
ROOT = Path(__file__).resolve().parent

def make_predictions(gold, improved):
    result = {}
    for i, row in enumerate(gold):
        skills = list(row['expected_skills'])
        # Baseline: misses the final expected skill for all 8 and adds 4 false positives.
        # Improved: misses the final expected skill for 2 and adds 1 false positive.
        if not improved or i in (0, 4):
            skills.pop()
        if (not improved and i in (0, 1, 2, 3)) or (improved and i == 1):
            skills.append('kubernetes')
        result[row['id']] = skills
    return result

def main():
    gold = json.loads((ROOT / 'golden_resumes.json').read_text())
    baseline = evaluate(gold, make_predictions(gold, False))
    improved = evaluate(gold, make_predictions(gold, True))
    report = {'evaluation_type':'deterministic_mock_example_not_live_gemini', 'resumes':len(gold),
              'baseline':baseline, 'improved':improved,
              'average_score_difference_points':round(improved['average_score']-baseline['average_score'],2),
              'precision_improvement_points':round(100*(improved['precision']-baseline['precision']),2),
              'recall_improvement_points':round(100*(improved['recall']-baseline['recall']),2)}
    (ROOT/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report, indent=2))
    return report

if __name__=='__main__': main()