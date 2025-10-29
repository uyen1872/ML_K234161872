import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
from sklearn.cluster import KMeans
import numpy as np
import pymysql
from flask import Flask
from flaskext.mysql import MySQL

app = Flask(__name__)


# ĐỊNH NGHĨA HÀM
def getConnect(server, port, database, username, password):
    """
    Kết nối đến MySQL, đã sửa lỗi font UTF-8.
    """
    try:
        mysql = MySQL()
        # MySQL config
        app.config['MYSQL_DATABASE_HOST'] = server
        app.config['MYSQL_DATABASE_PORT'] = port
        app.config['MYSQL_DATABASE_USER'] = username
        app.config['MYSQL_DATABASE_PASSWORD'] = password
        app.config['MYSQL_DATABASE_DB'] = database
        # === SỬA LỖI FONT TIẾNG VIỆT ===
        app.config['MYSQL_DATABASE_CHARSET'] = 'utf8'

        mysql.init_app(app)
        conn = mysql.connect()
        return conn
    except pymysql.MySQLError as err:
        print(f"Lỗi kết nối MySQL = {err}")
    return None


def closeConnection(conn):
    if conn is not None:
        conn.close()


def queryDataset(conn, sql):
    """
    Thực thi SQL và trả về DataFrame, đã sửa lỗi lấy tên cột.
    """
    cursor = conn.cursor()
    cursor.execute(sql)
    # Lấy dữ liệu
    data = cursor.fetchall()
    # Lấy tên cột từ cursor.description
    cols = [desc[0] for desc in cursor.description]
    # Tạo DataFrame
    df = pd.DataFrame(data, columns=cols)
    return df


def elbowMethod(df, columnsForElbow):
    """
    Vẽ biểu đồ Elbow Method để tìm K tối ưu.
    """
    X = df.loc[:, columnsForElbow].values
    inertia = []
    for n in range(1, 11):
        model = KMeans(n_clusters=n,
                       init='k-means++',
                       max_iter=500,
                       random_state=42)
        model.fit(X)
        inertia.append(model.inertia_)

    plt.figure(1, figsize=(15, 6))
    plt.plot(np.arange(1, 11), inertia, 'o')
    plt.plot(np.arange(1, 11), inertia, '-', alpha=0.5)
    plt.xlabel('Number of clusters'), plt.ylabel('Cluster sum of squared distances')
    plt.title('Elbow Method')
    plt.show()


def runKMeans(X, cluster):
    """
    Chạy K-Means và trả về kết quả.
    """
    model = KMeans(n_clusters=cluster,
                   init='k-means++',
                   max_iter=500,
                   random_state=42)
    model.fit(X)
    labels = model.labels_
    centroids = model.cluster_centers_
    y_kmeans = model.fit_predict(X)
    return y_kmeans, centroids, labels


def visualizeKMeans(X, y_kmeans, cluster, title, xlabel, ylabel, colors):
    """
    Trực quan hóa kết quả K-Means 2D.
    """
    plt.figure(figsize=(10, 10))
    for i in range(cluster):
        plt.scatter(X[y_kmeans == i, 0],
                    X[y_kmeans == i, 1],
                    s=100,
                    c=colors[i],
                    label=f'Cluster {i}')
    plt.title(title)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.legend()
    plt.show()


def showCustomerDetailsByCluster_Console(df_details, df_clustered, cluster_count):
    """
    In chi tiết khách hàng theo cụm ra console.
    (Đã sửa 'on' key cho CSDL Sakila)
    """
    print(f"\n--- 📋 BÁO CÁO CHI TIẾT KHÁCH HÀNG THEO CỤM (CONSOLE) ---")

    # Đảm bảo cột khóa là chữ thường
    cluster_results = df_clustered[['customer_id', 'cluster']]
    detailed_clusters = pd.merge(df_details, cluster_results, on='customer_id')

    for i in range(cluster_count):
        print(f"\n--- ⭐️ CỤM SỐ {i} ---")
        cluster_group = detailed_clusters[detailed_clusters['cluster'] == i]

        with pd.option_context('display.max_rows', None,
                               'display.max_columns', None,
                               'display.width', 1000):
            print(cluster_group)


def exportCustomerDetailsByCluster_WebFile(df_details, df_clustered, cluster_count, filename="cluster_report.html"):
    """
    Xuất chi tiết khách hàng theo cụm ra tệp HTML.
    (Đã sửa 'on' key và 'meta charset' cho CSDL Sakila)
    """
    print(f"\n--- 🌐 Đang tạo báo cáo Web ({filename}) ---")

    cluster_results = df_clustered[['customer_id', 'cluster']]

    # === SỬA LỖI KEY TẠI ĐÂY ===
    detailed_clusters = pd.merge(df_details, cluster_results, on='customer_id')

    html_string = f"""
    <html>
    <head>
        <meta charset="UTF-8"> 
        <title>Báo cáo phân cụm khách hàng</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; background-color: #f4f4f4; }}
            h1 {{ color: #333; }}
            h2 {{ color: #555; border-bottom: 2px solid #007BFF; padding-bottom: 5px; }}
            table {{ border-collapse: collapse; width: 100%; margin: 20px 0; box-shadow: 0 2px 3px rgba(0,0,0,0.1); }}
            th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
            th {{ background-color: #007BFF; color: white; }}
            tr:nth-child(even) {{ background-color: #f9f9f9; }}
            tr:hover {{ background-color: #f1f1f1; }}
        </style>
    </head>
    <body>
        <h1>Báo cáo chi tiết khách hàng (k={cluster_count})</h1>
    """

    for i in range(cluster_count):
        html_string += f"<h2>Cụm số {i}</h2>"
        cluster_group = detailed_clusters[detailed_clusters['cluster'] == i]
        html_string += cluster_group.to_html(index=False, border=0, escape=False)

    html_string += "</body></html>"

    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html_string)
        print(f"✅ Hoàn thành! Mở tệp '{filename}' trong trình duyệt của bạn để xem.")
    except Exception as e:
        print(f"❌ Lỗi khi ghi tệp: {e}")


# --- CÁC HÀM CHO BÀI TẬP 2

def list_customers_by_film(conn):
    """
    (Bài 2 - Hàm 1) Liệt kê các khách hàng đã thuê theo từng tên phim.
    """
    print("\n--- 📋 (1) BÁO CÁO KHÁCH HÀNG THEO TÊN PHIM ---")

    sql = """
    SELECT
        f.title,
        c.first_name,
        c.last_name,
        c.email
    FROM film f
    JOIN inventory i ON f.film_id = i.film_id
    JOIN rental r ON i.inventory_id = r.inventory_id
    JOIN customer c ON r.customer_id = c.customer_id
    ORDER BY f.title, c.last_name;
    """

    try:
        df = queryDataset(conn, sql)

        current_film = ""
        for index, row in df.iterrows():
            if row['title'] != current_film:
                current_film = row['title']
                print(f"\n--- 🎬 Phim: {current_film} ---")

            print(f"  - {row['first_name']} {row['last_name']} ({row['email']})")

    except Exception as e:
        print(f"❌ Lỗi khi truy vấn (Hàm 1): {e}")


def list_customers_by_category(conn):
    """
    (Bài 2 - Hàm 2) Liệt kê các khách hàng đã thuê theo từng category (loại bỏ trùng lặp).
    """
    print("\n--- 📋 (2) BÁO CÁO KHÁCH HÀNG THEO CATEGORY (KHÔNG TRÙNG LẶP) ---")

    sql = """
    SELECT DISTINCT
        cat.name AS category_name,
        c.first_name,
        c.last_name,
        c.email
    FROM category cat
    JOIN film_category fc ON cat.category_id = fc.category_id
    JOIN inventory i ON fc.film_id = i.film_id
    JOIN rental r ON i.inventory_id = r.inventory_id
    JOIN customer c ON r.customer_id = c.customer_id
    ORDER BY cat.name, c.last_name;
    """

    try:
        df = queryDataset(conn, sql)

        current_category = ""
        for index, row in df.iterrows():
            if row['category_name'] != current_category:
                current_category = row['category_name']
                print(f"\n--- 📁 Thể loại: {current_category} ---")

            print(f"  - {row['first_name']} {row['last_name']} ({row['email']})")

    except Exception as e:
        print(f"❌ Lỗi khi truy vấn (Hàm 2): {e}")


# KHU VỰC SCRIPT CHÍNH
def main():
    """
    Hàm chính để chạy toàn bộ bài tập Sakila.
    """
    print("--- 🚀 Bắt đầu Script Phân tích CSDL Sakila ---")
    # Thay đổi 'database' thành 'sakila'
    conn = getConnect('localhost', 3306, 'sakila', 'root', '@Obama123')

    if conn:
        print("✅ Kết nối CSDL Sakila thành công.")

        # --- Thực thi Bài 2 - Phần (1) ---
        list_customers_by_film(conn)

        # --- Thực thi Bài 2 - Phần (2) ---
        list_customers_by_category(conn)

        # --- Thực thi Bài 2 - Phần (3): K-Means Clustering ---
        print("\n--- 📊 (3) BẮT ĐẦU PHÂN CỤM K-MEANS ---")

        # df1: Chứa toàn bộ chi tiết khách hàng (dùng để báo cáo)
        sql1 = "SELECT * FROM customer"
        df1 = queryDataset(conn, sql1)
        # Chuẩn hóa tên cột về chữ thường để merge
        df1.columns = [col.lower() for col in df1.columns]

        # df2: Chứa các thuộc tính để phân cụm
        sql2 = """
        SELECT
            c.customer_id,
            COALESCE(r.total_rentals, 0) AS total_rentals,
            COALESCE(p.total_spent, 0) AS total_spent
        FROM
            customer c
        LEFT JOIN (
            SELECT customer_id, COUNT(rental_id) AS total_rentals
            FROM rental
            GROUP BY customer_id
        ) r ON c.customer_id = r.customer_id
        LEFT JOIN (
            SELECT customer_id, SUM(amount) AS total_spent
            FROM payment
            GROUP BY customer_id
        ) p ON c.customer_id = p.customer_id;
        """
        df2 = queryDataset(conn, sql2)
        # Chuẩn hóa tên cột về chữ thường
        df2.columns = [col.lower() for col in df2.columns]

        print("\n--- Dữ liệu để phân cụm (Total Rentals, Total Spent) ---")
        print(df2.describe())

        columns_to_cluster = ['total_rentals', 'total_spent']
        elbowMethod(df2, columns_to_cluster)

        # Dựa vào biểu đồ Elbow, chọn K (ví dụ K=5)
        k_cluster = 5
        print(f"\n--- Chạy K-Means với K = {k_cluster} ---")

        X = df2.loc[:, columns_to_cluster].values
        colors = ['red', 'green', 'blue', 'purple', 'black', 'pink', 'orange']

        y_kmeans, centroids, labels = runKMeans(X, k_cluster)
        df2["cluster"] = labels

        # Gọi hàm báo cáo
        # df1 (chi tiết) và df2 (đã phân cụm) đều có 'customer_id' viết thường
        showCustomerDetailsByCluster_Console(df1, df2, k_cluster)
        exportCustomerDetailsByCluster_WebFile(df1, df2, k_cluster, filename="sakila_cluster_report.html")

        # Trực quan hóa kết quả
        visualizeKMeans(X,
                        y_kmeans,
                        k_cluster,
                        "Clusters of Customers (Sakila)",
                        "Total Rentals",
                        "Total Spent",
                        colors)

        # Đóng kết nối
        closeConnection(conn)
        print("\n--- ✅ Hoàn thành. Đã đóng kết nối MySQL. ---")
    else:
        print("--- ❌ Thất bại. Không thể kết nối đến CSDL 'sakila'. ---")


# Chạy hàm main
if __name__ == "__main__":
    main()