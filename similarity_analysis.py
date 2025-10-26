import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import os
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize

nltk.data.path.append('/usr/local/share/nltk_data')

def remove_stopwords(text):
    tokens = word_tokenize(text.lower())
    stop_words = set(stopwords.words('english'))
    filtered_tokens = [token for token in tokens if token.isalnum() and token not in stop_words]
    return ' '.join(filtered_tokens)


def calculate_similarity(df):
    texts = df.iloc[:, 0]
    categories = df.iloc[:, 1]

    texts = texts.apply(remove_stopwords)

    vectorizer = TfidfVectorizer()
    text_vectors = vectorizer.fit_transform(texts)

    category_similarities = {}
    for category in set(categories):
        category_indices = np.where(categories == category)[0]
        category_vectors = text_vectors[category_indices]
        category_similarity_matrix = cosine_similarity(category_vectors)
        category_similarity = np.mean(category_similarity_matrix[np.triu_indices(len(category_indices), k=1)])
        category_similarities[category] = category_similarity

    return category_similarities


def combine_and_analyze(year, folder_path):
    # 文件路径
    filename = f"{year}_*_risk_factors.csv"

    file_paths = [os.path.join(folder_path, f) for f in os.listdir(folder_path)
                  if f.endswith('.csv') and f.startswith(f"{year}_") and 'risk_factors' in f]
    combined_df = pd.DataFrame()

    for file_path in file_paths:
        df = pd.read_csv(file_path)
        combined_df = pd.concat([combined_df, df], ignore_index=True)

    category_similarities = calculate_similarity(combined_df)

    return category_similarities



folder_path="labeled_output_new"

years = [2022, 2023, 2024]
all_similarities = {}
for year in years:
    all_similarities[year] = combine_and_analyze(year, folder_path)

result_df = pd.DataFrame(columns=['Year', 'Category', 'Similarity', 'Increase'])

for year in years:
    similarities = all_similarities[year]
    for category, similarity in similarities.items():
        prev_year = year - 1
        prev_similarity = all_similarities.get(prev_year, {}).get(category)
        increase = similarity - prev_similarity if prev_similarity is not None else None
        new_row = pd.DataFrame({
            'Year': [year],
            'Category': [category],
            'Similarity': [similarity],
            'Increase': [increase]
        })
        result_df = pd.concat([result_df, new_row], ignore_index=True)

# 计算每一年除 -1 之外所有分组的平均值
yearly_avg = result_df.groupby('Year')['Similarity'].mean()
for year, avg in yearly_avg.items():
    new_row = pd.DataFrame({
        'Year': [year],
        'Category': ['Average'],
        'Similarity': [avg],
        'Increase': [None]
    })
    result_df = pd.concat([result_df, new_row], ignore_index=True)

result_df.to_csv('similarity_results.csv', index=False)

print(result_df)