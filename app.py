from flask import Flask, render_template, request, redirect, url_for
import csv, os
from datetime import datetime
from collections import defaultdict

app = Flask(__name__)

DATA_FILE = "expenses.csv"
INCOME_FILE = "income.csv"
BALANCE_FILE = "balance.txt"
CATEGORY_FILE = "categories.txt"
INCOME_CATEGORY_FILE = "income_categories.txt"

from collections import defaultdict

def get_expense_by_category():
    from collections import defaultdict
    data = defaultdict(int)
    try:
        with open(DATA_FILE, "r", encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader)
            for row in reader:
                category = row[2]
                amount = int(row[1])
                data[category] += amount
    except: pass
    # Sắp xếp từ nhiều đến ít
    sorted_data = dict(sorted(data.items(), key=lambda x: x[1], reverse=True))
    return sorted_data


def get_expense_by_day():
    data = defaultdict(int)
    try:
        with open(DATA_FILE, "r", encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader)
            for row in reader:
                date = row[0][:10]
                amount = int(row[1])
                data[date] += amount
    except: pass
    # Sắp xếp theo ngày giảm dần và lấy 10 ngày mới nhất
    sorted_data = dict(sorted(data.items(), reverse=True)[:10])
    return dict(reversed(sorted_data.items()))  # đảo lại để hiển thị từ cũ đến mới


def get_expense_by_month():
    data = defaultdict(int)
    try:
        with open(DATA_FILE, "r", encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader)
            for row in reader:
                month = row[0][:7]
                amount = int(row[1])
                data[month] += amount
    except: pass
    sorted_data = dict(sorted(data.items(), reverse=True)[:10])
    return dict(reversed(sorted_data.items()))



def init_files():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", newline='', encoding='utf-8') as f:
            csv.writer(f).writerow(["Thời gian", "Số tiền", "Danh mục", "Ghi chú"])
    if not os.path.exists(INCOME_FILE):
        with open(INCOME_FILE, "w", newline='', encoding='utf-8') as f:
            csv.writer(f).writerow(["Thời gian", "Số tiền", "Danh mục", "Ghi chú"])
    if not os.path.exists(BALANCE_FILE):
        with open(BALANCE_FILE, "w") as f:
            f.write("0")

def load_categories():
    try:
        with open(CATEGORY_FILE, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip()]
    except:
        return []

def load_income_categories():
    try:
        with open(INCOME_CATEGORY_FILE, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip()]
    except:
        return []

def get_balance():
    with open(BALANCE_FILE, "r") as f:
        return int(f.read())

def update_balance(amount):
    with open(BALANCE_FILE, "w") as f:
        f.write(str(amount))

def format_vnd(amount):
    return "{:,}".format(int(amount)).replace(",", ".")

init_files()

@app.route("/", methods=["GET", "POST"])
def index():
    message = ""
    selected_date = request.args.get("filter_date", "")
    selected_category = request.args.get("filter_category", "")

    filtered_expenses = []
    try:
        with open(DATA_FILE, "r", encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader)
            for row in reader:
                date_match = selected_date in row[0] if selected_date else True
                category_match = row[2] == selected_category if selected_category else True
                if date_match and category_match:
                    filtered_expenses.append(row)
    except: pass

    # Tính thống kê từ filtered_expenses
    from collections import defaultdict
    expense_by_category = defaultdict(int)
    expense_by_day = defaultdict(int)
    expense_by_month = defaultdict(int)

    for row in filtered_expenses:
        amount = int(row[1])
        expense_by_category[row[2]] += amount
        expense_by_day[row[0][:10]] += amount
        expense_by_month[row[0][:7]] += amount

    # Sắp xếp từ nhiều đến ít
    expense_by_category = dict(sorted(expense_by_category.items(), key=lambda x: x[1], reverse=True))
    expense_by_day = dict(sorted(expense_by_day.items()))
    expense_by_month = dict(sorted(expense_by_month.items()))

    # Thu nhập (không lọc)
    incomes = []
    try:
        with open(INCOME_FILE, "r", encoding='utf-8') as f:
            incomes = list(csv.reader(f))[1:]
    except: pass

    return render_template("index.html",
        expenses=filtered_expenses,
        incomes=incomes,
        balance=format_vnd(get_balance()),
        message=message,
        categories=load_categories(),
        income_categories=load_income_categories(),
        format_vnd=format_vnd,
        expense_by_category=expense_by_category,
        expense_by_day=expense_by_day,
        expense_by_month=expense_by_month,
        selected_date=selected_date,
        selected_category=selected_category
    )


@app.route("/edit_expense/<int:index>", methods=["GET", "POST"])
def edit_expense(index):
    with open(DATA_FILE, "r", encoding='utf-8') as f:
        rows = list(csv.reader(f))
    header, data = rows[0], rows[1:]
    old_amount = int(data[index][1])

    if request.method == "POST":
        new_amount = int(request.form["amount"])
        data[index] = [request.form["time"], str(new_amount), request.form["category"], request.form["note"]]
        with open(DATA_FILE, "w", newline='', encoding='utf-8') as f:
            csv.writer(f).writerows([header] + data)
        update_balance(get_balance() + old_amount - new_amount)
        return redirect(url_for("index"))

    return render_template("edit_expense.html",
                           expense=data[index],
                           index=index,
                           categories=load_categories())

@app.route("/delete_expense/<int:index>")
def delete_expense(index):
    with open(DATA_FILE, "r", encoding='utf-8') as f:
        rows = list(csv.reader(f))
    header, data = rows[0], rows[1:]
    deleted_amount = int(data[index][1])
    data.pop(index)
    with open(DATA_FILE, "w", newline='', encoding='utf-8') as f:
        csv.writer(f).writerows([header] + data)
    update_balance(get_balance() + deleted_amount)
    return redirect(url_for("index"))

@app.route("/edit_income/<int:index>", methods=["GET", "POST"])
def edit_income(index):
    with open(INCOME_FILE, "r", encoding='utf-8') as f:
        rows = list(csv.reader(f))
    header, data = rows[0], rows[1:]
    old_amount = int(data[index][1])

    if request.method == "POST":
        new_amount = int(request.form["amount"])
        data[index] = [request.form["time"], str(new_amount), request.form["category"], request.form["note"]]
        with open(INCOME_FILE, "w", newline='', encoding='utf-8') as f:
            csv.writer(f).writerows([header] + data)
        update_balance(get_balance() - old_amount + new_amount)
        return redirect(url_for("index"))

    return render_template("edit_income.html",
                           income=data[index],
                           index=index,
                           income_categories=load_income_categories())

@app.route("/delete_income/<int:index>")
def delete_income(index):
    with open(INCOME_FILE, "r", encoding='utf-8') as f:
        rows = list(csv.reader(f))
    header, data = rows[0], rows[1:]
    deleted_amount = int(data[index][1])
    data.pop(index)
    with open(INCOME_FILE, "w", newline='', encoding='utf-8') as f:
        csv.writer(f).writerows([header] + data)
    update_balance(get_balance() - deleted_amount)
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000, debug=True)
