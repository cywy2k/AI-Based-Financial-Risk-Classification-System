import pandas as pd
from bs4 import BeautifulSoup
import os
import json
import requests
from openai import OpenAI
import numpy as np

# 你的 DeepSeek API Key （建议用环境变量管理）
API_KEY = ''   # 请在系统环境变量中设置 API Key
API_URL = ""

# 初始化 DeepSeek 客户端
client = OpenAI(
    api_key=API_KEY,
    base_url=API_URL
)

# 预定义的初始金融风险分类
RISK_CATEGORIES = """
A. Macroeconomic Risks
1. Economic Recession Risk
2. Interest Rate Fluctuation Risk
3. Exchange Rate Fluctuation Risk

B. Industry Competition Risks
4. Market Share Erosion Risk
5. Price War Risk
6. Technological Substitution Risk

C. Operational Management Risks
7. Supply Chain Disruption Risk
8. Low Productivity Risk
9. Brain Drain Risk

D. Financial Risks
10. Debt Default Risk
11. Capital Liquidity Risk
12. Financial Fraud Risk

E. Legal and Compliance Risks
13. Regulatory Change Risk
14. Contract Breach Risk
15. Intellectual Property Infringement Risk

F. Data Security Risks
16. Data Breach Risk
17. Cyber Attack Risk
18. Data Storage Risk

G. Strategic Decision-Making Risks
19. Investment Mistake Risk
20. Business Expansion Failure Risk
21. Strategic Transformation Difficulty Risk

H. Natural Disaster and Force Majeure Risks
22. Natural Disaster Impact Risk
23. Public Health Incident Risk
24. Political Turmoil Risk

I. Customer Dependence Risks
25. Major Customer Loss Risk
26. Customer Credit Risk
27. Customer Demand Change Risk

J. Innovation and R&D Risks
28. R&D Failure Risk
29. Long R&D Cycle Risk
30. R&D Cost Overrun Risk
"""

def classify_risk(text, risk_categories):
    """ 调用 DeepSeek API 对文本进行风险分类 """
    
    # 生成 Prompt
    prompt = f"""
    You are an expert in financial risk analysis. Your task is to classify the following risk disclosure into one of the second-level predefined categories.

    Categories:
    {risk_categories}

    Text:
    "{text}"

    Please classify this risk under the most appropriate second-level category and output only the category label (eg: 1 or 29).
    If the text does not belong to any of the predefined categories, please output -1.
    """

    try:
        # 发送 API 请求
        completion = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "You are a financial risk classification assistant."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3
        )

        # 解析响应结果
        response = completion.choices[0].message.content.strip()
        return response if response.isdigit() else -1  # 返回分类结果或 -1 表示未分类  

    except requests.exceptions.RequestException as e:
        print(f"API 请求失败: {e}")
        return "API_ERROR"
    except Exception as e:
        print(f"未知错误: {e}")
        return "UNKNOWN_ERROR"
    
def change_risk_category(year, unclassified_texts, classified_risk_agg, current_categories):
    """
    Analyze unclassified texts and return updated risk categories in the original format.
    
    Args:
        year (str): The year being analyzed (e.g., "2020")
        unclassified_texts (list): List of unclassified text paragraphs
        
    Returns:
        str: Updated RISK_CATEGORIES string in the original format with:
             - New categories added in logical groups
             - Continuous numbering maintained
             - Original formatting preserved
    """
    if not unclassified_texts:
        return current_categories  # Return original if no unclassified texts

    prompt = f"""You are a financial risk taxonomy expert. Analyze this {year} unclassified risk disclosures 
and suggest updates to the existing risk categories. Maintain the EXACT same format as the original.

Current Categories (maintain this exact format):
{current_categories}

Statistical data on risk classification results for the year {year}:
{classified_risk_agg}

Unclassified Texts to Analyze:
{unclassified_texts}

Instructions:
1. Suggest additions that are clearly missing from current categories or deletions that are no longer relevant
2. The number of additions or deletions should be limited to 1-2
3. Ensure the new categories are logically grouped with existing ones
2. Follow the form of current_categories
3. Return ONLY the updated categories string
4. Ensure the first level (A, B and so on) and second level (1, 2 and so on) numbering is continuous.

Output JUST the updated categories text, nothing else."""

    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "You are a financial risk classification assistant."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3
        )
        
        # Extract and clean the response
        updated_categories = response.choices[0].message.content.strip()
        
        # Verify the format matches by checking basic structure
        if "A. " in updated_categories and "1. " in updated_categories:
            return updated_categories
        else:
            print("Warning: Format validation failed, returning original categories")
            return current_categories

    except Exception as e:
        print(f"Error updating categories: {e}")
        return current_categories  # Return original on error


if __name__ == "__main__":
    # 指定输入和输出文件夹路径
    input_folder = "/home/ychenoy/capstone/risk_factor_all"   # JSON 文件所在的文件夹
    output_folder = "/home/ychenoy/capstone/all/labeled_output_cyw"  # 存放 CSV 文件的文件夹
    unclassified_output_folder = "/home/ychenoy/capstone/all/unclassified_texts"  # 存放未分类文本的文件夹

    # 确保输出文件夹存在
    os.makedirs(output_folder, exist_ok=True)
    os.makedirs(unclassified_output_folder, exist_ok=True)

    # 获取所有 JSON 文件并按年份排序
    files = [f for f in os.listdir(input_folder) if f.endswith(".json")]
    files_sorted = sorted(files, key=lambda x: x[:4])  # 按前四位（年份）排序

    # 初始化变量
    current_categories = RISK_CATEGORIES
    yearly_stats = {}
    
    current_year = None
    current_year_unclassified = []
    current_year_classified_counts = {}

    for filename in files_sorted:
        file_year = filename[:4]
        
        # 如果年份变化，处理上一年的数据并更新分类标准
        if current_year is not None and file_year != current_year:
            # 保存上一年未分类文本
            yearly_stats[current_year] = {
                'unclassified': current_year_unclassified,
                'classified_counts': current_year_classified_counts
            }
            
            # 更新风险分类标准
            print(f"\n正在更新{current_year}年的风险分类标准...")
            current_categories = change_risk_category(
                current_year,
                current_year_unclassified,
                json.dumps(current_year_classified_counts, indent=2),
                current_categories
            )
            print("更新后的风险分类标准:")
            print(current_categories)

            yearly_category_path = os.path.join(output_folder, f"risk_categories_{current_year}.txt")
            with open(yearly_category_path, "w", encoding="utf-8") as f:
                f.write(current_categories)
            
            # 重置当前年统计
            current_year_unclassified = []
            current_year_classified_counts = {}



        current_year = file_year
        json_path = os.path.join(input_folder, filename)
        csv_filename = filename.replace(".json", ".csv")
        csv_path = os.path.join(output_folder, csv_filename)

        # 检查 CSV 文件是否已存在
        if os.path.exists(csv_path):
            print(f"跳过: {csv_path} 已存在")
            continue

        # 读取 JSON 文件
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # 解析 JSON 并存入 DataFrame
        rows = []
        for entry in data:
            for big_title, small_dict in entry.items():
                if isinstance(small_dict, str):
                    full_text = f"{big_title}: {small_dict}"
                    category = classify_risk(full_text, current_categories)
                    rows.append([full_text, category])
                    
                    # 统计分类结果
                    if category == -1:
                        current_year_unclassified.append(full_text)
                    elif category not in ["API_ERROR", "UNKNOWN_ERROR"]:
                        current_year_classified_counts[category] = current_year_classified_counts.get(category, 0) + 1
                        
                elif isinstance(small_dict, dict):
                    for small_title, text in small_dict.items():
                        full_text = f"{big_title} - {small_title}: {text}"
                        category = classify_risk(full_text, current_categories)
                        rows.append([full_text, category])
                        
                        # 统计分类结果
                        if category == -1:
                            current_year_unclassified.append(full_text)
                        elif category not in ["API_ERROR", "UNKNOWN_ERROR"]:
                            current_year_classified_counts[category] = current_year_classified_counts.get(category, 0) + 1

        # 创建 DataFrame
        df = pd.DataFrame(rows, columns=["paragraph", "category"])

        # 保存 CSV 文件
        df.to_csv(csv_path, index=False, encoding="utf-8")
        print(f"已处理: {json_path} -> {csv_path}")

    # 处理最后一年的数据
    if current_year:
        yearly_stats[current_year] = {
            'unclassified': current_year_unclassified,
            'classified_counts': current_year_classified_counts
        }
        
        # 更新最后一年的风险分类标准
        print(f"\n正在更新{current_year}年的风险分类标准...")
        current_categories = change_risk_category(
            current_year,
            current_year_unclassified,
            json.dumps(current_year_classified_counts, indent=2),
            current_categories
        )

    
    # 保存所有未分类文本和统计结果
    with open(os.path.join(unclassified_output_folder, "yearly_stats.json"), "w", encoding="utf-8") as f:
        json.dump(yearly_stats, f, ensure_ascii=False, indent=4)
        
    # 保存最终的风险分类标准
    with open(os.path.join(output_folder, "final_risk_categories.txt"), "w", encoding="utf-8") as f:
        f.write(current_categories)

    print("\n处理完成!")
    print(f"CSV 文件保存在: {output_folder}")
    print(f"未分类文本和统计结果保存在: {unclassified_output_folder}")
    print(f"最终风险分类标准保存为: {os.path.join(output_folder, 'final_risk_categories.txt')}")