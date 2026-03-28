import os
from typing import List, Tuple


def _calculate_conciseness_score_from_lines(lines: List[str]) -> int:
    """
    (重构后) 根据传入的文件行列表计算“简洁度分数”。
    它不再自己打开和读取文件。
    """
    max_test_case_length = 0
    current_test_case_length = 0
    brace_count = 0
    in_test_case = False

    for line in lines:
        stripped_line = line.strip()

        if stripped_line.startswith("TEST_F("):
            if in_test_case:
                max_test_case_length = max(max_test_case_length, current_test_case_length)
            in_test_case = True
            brace_count = 0
            current_test_case_length = 1

        if in_test_case:
            current_test_case_length += 1
            brace_count += line.count('{')
            brace_count -= line.count('}')

            if brace_count == 0 and '{' in line or in_test_case and brace_count == 0 and current_test_case_length > 1:
                max_test_case_length = max(max_test_case_length, current_test_case_length)
                in_test_case = False

    return max_test_case_length if max_test_case_length > 0 else float('inf')


def get_service_func_ct_shot(service_func_ct_root_dir_abs_path: str) -> str:
    """
    (重构后) 获取最合适的C++测试用例文件内容作为shot。
    此版本更高效，只读取一次文件，并使用单一列表和元组排序。
    """
    candidates: List[Tuple[int, int, str]] = []

    for dirpath, _, filenames in os.walk(service_func_ct_root_dir_abs_path):
        for filename in filenames:
            if filename.endswith("_test.cpp"):
                file_path = os.path.join(dirpath, filename)

                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()
                except OSError:
                    continue

                score = _calculate_conciseness_score_from_lines(lines)
                content = "".join(lines)
                priority = 0 if "invoke" in content or "outBoundP" in content else 1
                candidates.append((priority, score, file_path))

    if not candidates:
        return ""

    candidates.sort()
    selected_file_path = candidates[0][2]

    with open(selected_file_path, encoding='utf-8', errors='ignore') as f:
        file_content = f.read()

    return f"```cpp\n{file_content}\n```"
