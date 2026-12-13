import { isPassingCheckLog, parseAuditVerdict, validateAuditFreshness } from "../dist/craft/verdict.js";

// 코드 수정 전의 성공 기록만으로 이번 검토를 통과할 수 있는지 확인한다.
const verdict = parseAuditVerdict("**AUDIT VERDICT: APPROVE**");
const lastCheckBeforeReview = 1;
const logs = [];

function showCheck(number, exitCode) {
	const passed = isPassingCheckLog(`--- exit ${exitCode} ---`);
	logs.push({ number, passed });
	const result = validateAuditFreshness(verdict, lastCheckBeforeReview, logs);
	const status = result.ok ? "통과" : `보류 (${result.reason})`;
	console.log(`검사 ${number} · ${passed ? "성공" : "실패"} → ${status}`);
}

console.log(`최종 검토 의견은 ${verdict}입니다. 검사 1이 끝난 뒤 코드를 수정했습니다.`);
showCheck(1, 0);
showCheck(2, 1);
showCheck(3, 0);
