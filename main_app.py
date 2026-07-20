import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
from tkcalendar import DateEntry
from datetime import datetime
import pandas as pd

class SubscriptionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("نظام إدارة الاقتطاعات - الجمعية الأردنية")
        self.root.geometry("1600x1020")
        self.root.state('zoomed')
        
        self.conn = sqlite3.connect('subscriptions.db')
        self.create_tables()
        
        self.employee_name = self.get_employee_name()
        self.selected_id = None
        
        self.setup_ui()
        self.update_total_amount()
        self.load_table()
    
    def create_tables(self):
        cursor = self.conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY, employee_name TEXT)''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS employees (id INTEGER PRIMARY KEY, full_name TEXT UNIQUE, national_id TEXT)''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY, date TEXT, employee_id INTEGER,
                subscriber_status TEXT, previous_deduction REAL DEFAULT 0,
                current_deduction REAL, actions TEXT, num_lines INTEGER DEFAULT 0,
                details TEXT, total_amount REAL
            )
        ''')
        self.conn.commit()
    
    def get_employee_name(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT employee_name FROM settings LIMIT 1")
        result = cursor.fetchone()
        if result and result[0]:
            return result[0]
        name = simpledialog.askstring("مرحباً", "أدخل اسمك الرباعي (الموظف المسؤول):", parent=self.root)
        if not name or not name.strip():
            name = "موظف الجمعية"
        cursor.execute("INSERT INTO settings (employee_name) VALUES (?)", (name.strip(),))
        self.conn.commit()
        return name.strip()
    
    def setup_ui(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.entry_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.entry_frame, text="إدخال بيانات جديدة")
        self.setup_entry_tab()
        
        self.search_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.search_frame, text="بحث وتقارير")
        self.setup_search_tab()
    
    def setup_entry_tab(self):
        frame = self.entry_frame
        tk.Label(frame, text=f"الموظف المسؤول: {self.employee_name}", font=("Arial", 16, "bold"), fg="darkblue").pack(pady=8)
        
        main = ttk.LabelFrame(frame, text="بيانات الاقتطاع", padding=15)
        main.pack(fill=tk.X, padx=20, pady=5)
        
        row = 0
        tk.Label(main, text="التاريخ:", font=("Arial", 11)).grid(row=row, column=2, sticky="e", padx=10, pady=8)
        self.date_entry = DateEntry(main, width=15, date_pattern='yyyy-mm-dd', font=("Arial", 10))
        self.date_entry.grid(row=row, column=1, sticky="w", padx=10)
        self.date_entry.set_date(datetime.now().date())
        row += 1

        tk.Label(main, text="الاسم الرباعي:", font=("Arial", 11)).grid(row=row, column=2, sticky="e", padx=10, pady=8)
        self.name_entry = tk.Entry(main, width=45, font=("Arial", 10))
        self.name_entry.grid(row=row, column=1, sticky="w", padx=10)
        row += 1

        tk.Label(main, text="الرقم الوطني:", font=("Arial", 11)).grid(row=row, column=2, sticky="e", padx=10, pady=8)
        self.nid_entry = tk.Entry(main, width=30, font=("Arial", 10))
        self.nid_entry.grid(row=row, column=1, sticky="w", padx=10)
        row += 1

        tk.Label(main, text="وضع المشترك:", font=("Arial", 11)).grid(row=row, column=2, sticky="e", padx=10, pady=8)
        self.status_var = tk.StringVar(value="جديد")
        ttk.Radiobutton(main, text="جديد", variable=self.status_var, value="جديد").grid(row=row, column=1, sticky="w")
        ttk.Radiobutton(main, text="قديم", variable=self.status_var, value="قديم").grid(row=row, column=0, sticky="w")
        row += 1

        tk.Label(main, text="مبلغ الاقتطاع السابق (د.ا):", font=("Arial", 11)).grid(row=row, column=2, sticky="e", padx=10, pady=8)
        self.prev_entry = tk.Entry(main, width=20, font=("Arial", 10))
        self.prev_entry.grid(row=row, column=1, sticky="w", padx=10)
        row += 1

        tk.Label(main, text="مبلغ الاقتطاع الحالي (د.ا):", font=("Arial", 11)).grid(row=row, column=2, sticky="e", padx=10, pady=8)
        self.curr_entry = tk.Entry(main, width=20, font=("Arial", 10))
        self.curr_entry.grid(row=row, column=1, sticky="w", padx=10)
        row += 1

        tk.Label(main, text="الإجراء المطلوب:", font=("Arial", 11)).grid(row=row, column=2, sticky="e", padx=10, pady=8)
        self.action_vars = {}
        actions = ["انتساب", "خطوط زين", "خطوط امنية", "تأمين صحي"]
        for i, act in enumerate(actions):
            var = tk.BooleanVar()
            ttk.Checkbutton(main, text=act, variable=var).grid(row=row + i//2, column=1 - i%2, sticky="w", padx=8, pady=4)
            self.action_vars[act] = var
        row += 2

        tk.Label(main, text="عدد الخطوط:", font=("Arial", 11)).grid(row=row, column=2, sticky="e", padx=10, pady=8)
        self.lines_entry = tk.Entry(main, width=15, font=("Arial", 10))
        self.lines_entry.grid(row=row, column=1, sticky="w", padx=10)
        row += 1

        tk.Label(main, text="تفاصيل إضافية:", font=("Arial", 11)).grid(row=row, column=2, sticky="e", padx=10, pady=8)
        self.details_entry = tk.Entry(main, width=60, font=("Arial", 10))
        self.details_entry.grid(row=row, column=1, columnspan=2, sticky="w", padx=10)
        row += 1

        btn_frame = ttk.Frame(main)
        btn_frame.grid(row=row, column=0, columnspan=3, pady=15)

        tk.Button(btn_frame, text="إضافة سجل", command=self.add_record, bg="#006400", fg="white", width=18, height=2).pack(side=tk.LEFT, padx=8)
        tk.Button(btn_frame, text="تعديل السجل", command=self.edit_record, bg="#1E90FF", fg="white", width=18, height=2).pack(side=tk.LEFT, padx=8)
        tk.Button(btn_frame, text="حذف السجل", command=self.delete_record, bg="#DC143C", fg="white", width=18, height=2).pack(side=tk.LEFT, padx=8)
        
        self.total_label = tk.Label(btn_frame, text="الإجمالي الكلي: 0.00 د.ا", font=("Arial", 18, "bold"), fg="#006400")
        self.total_label.pack(side=tk.RIGHT, padx=30)
        
        table_frame = ttk.LabelFrame(frame, text="السجلات", padding=10)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        columns = ("ID", "الاسم", "الحالة", "الإجراءات", "السابق", "الحالي", "الإجمالي")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)
        self.tree.heading("ID", text="ID")
        self.tree.column("ID", width=50)
        for col in columns[1:]:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=140)
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)
    
    def load_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT s.id, e.full_name, s.subscriber_status, s.actions, 
                   s.previous_deduction, s.current_deduction, s.total_amount 
            FROM subscriptions s JOIN employees e ON s.employee_id = e.id 
            ORDER BY s.id DESC
        ''')
        for row in cursor.fetchall():
            self.tree.insert("", tk.END, values=row)
    
    def on_tree_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0])['values']
        self.selected_id = values[0]
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT s.date, e.full_name, e.national_id, s.subscriber_status,
                   s.previous_deduction, s.current_deduction, s.actions,
                   s.num_lines, s.details
            FROM subscriptions s JOIN employees e ON s.employee_id = e.id
            WHERE s.id = ?
        ''', (self.selected_id,))
        row = cursor.fetchone()
        if row:
            self.date_entry.set_date(row[0])
            self.name_entry.delete(0, tk.END); self.name_entry.insert(0, row[1] or "")
            self.nid_entry.delete(0, tk.END); self.nid_entry.insert(0, row[2] or "")
            self.status_var.set(row[3] or "جديد")
            self.prev_entry.delete(0, tk.END); self.prev_entry.insert(0, str(row[4] or 0))
            self.curr_entry.delete(0, tk.END); self.curr_entry.insert(0, str(row[5] or 0))
            self.clear_checkbuttons()
            if row[6]:
                for act in [a.strip() for a in row[6].split(",")]:
                    if act in self.action_vars:
                        self.action_vars[act].set(True)
            self.lines_entry.delete(0, tk.END); self.lines_entry.insert(0, str(row[7] or 0))
            self.details_entry.delete(0, tk.END); self.details_entry.insert(0, row[8] or "")
    
    def clear_checkbuttons(self):
        for v in self.action_vars.values():
            v.set(False)
    
    def clear_entries(self):
        self.date_entry.set_date(datetime.now().date())
        for entry in [self.name_entry, self.nid_entry, self.prev_entry, self.curr_entry, self.lines_entry, self.details_entry]:
            entry.delete(0, tk.END)
        self.clear_checkbuttons()
    
    def add_record(self):
        try:
            date = self.date_entry.get()
            name = self.name_entry.get().strip()
            nid = self.nid_entry.get().strip()
            if not name or not nid:
                messagebox.showerror("خطأ", "الاسم والرقم الوطني مطلوبان")
                return
            
            cursor = self.conn.cursor()
            cursor.execute("INSERT OR IGNORE INTO employees (full_name, national_id) VALUES (?, ?)", (name, nid))
            cursor.execute("SELECT id FROM employees WHERE full_name = ?", (name,))
            emp_id = cursor.fetchone()[0]
            
            status = self.status_var.get()
            prev = float(self.prev_entry.get() or 0)
            curr = float(self.curr_entry.get() or 0)
            actions_list = [a for a, v in self.action_vars.items() if v.get()]
            actions_str = ", ".join(actions_list)
            num_lines = int(self.lines_entry.get() or 0)
            details = self.details_entry.get()
            
            # الحساب الجديد: الحالي - السابق مع فاصلتين
            total = round(curr - prev, 2)
            
            cursor.execute('''
                INSERT INTO subscriptions (date, employee_id, subscriber_status, previous_deduction, 
                current_deduction, actions, num_lines, details, total_amount)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (date, emp_id, status, prev, curr, actions_str, num_lines, details, total))
            
            self.conn.commit()
            messagebox.showinfo("نجاح", "تم إضافة السجل بنجاح")
            self.load_table()
            self.clear_entries()
            self.update_total_amount()
        except Exception as e:
            messagebox.showerror("خطأ", str(e))
    
    def edit_record(self):
        if not self.selected_id:
            messagebox.showwarning("تحذير", "الرجاء اختيار سجل من الجدول أولاً")
            return
        try:
            date = self.date_entry.get()
            name = self.name_entry.get().strip()
            nid = self.nid_entry.get().strip()
            if not name or not nid:
                messagebox.showerror("خطأ", "الاسم والرقم الوطني مطلوبان")
                return
            
            cursor = self.conn.cursor()
            cursor.execute("INSERT OR IGNORE INTO employees (full_name, national_id) VALUES (?, ?)", (name, nid))
            cursor.execute("SELECT id FROM employees WHERE full_name = ?", (name,))
            emp_id = cursor.fetchone()[0]
            
            status = self.status_var.get()
            prev = float(self.prev_entry.get() or 0)
            curr = float(self.curr_entry.get() or 0)
            actions_list = [a for a, v in self.action_vars.items() if v.get()]
            actions_str = ", ".join(actions_list)
            num_lines = int(self.lines_entry.get() or 0)
            details = self.details_entry.get()
            total = round(curr - prev, 2)
            
            cursor.execute('''
                UPDATE subscriptions SET date=?, employee_id=?, subscriber_status=?, previous_deduction=?, 
                current_deduction=?, actions=?, num_lines=?, details=?, total_amount=? WHERE id=?
            ''', (date, emp_id, status, prev, curr, actions_str, num_lines, details, total, self.selected_id))
            
            self.conn.commit()
            messagebox.showinfo("نجاح", "تم تعديل السجل بنجاح")
            self.load_table()
            self.clear_entries()
            self.selected_id = None
            self.update_total_amount()
        except Exception as e:
            messagebox.showerror("خطأ", str(e))
    
    def delete_record(self):
        if not self.selected_id:
            messagebox.showwarning("تحذير", "الرجاء اختيار سجل من الجدول أولاً")
            return
        if messagebox.askyesno("تأكيد الحذف", "هل أنت متأكد من حذف هذا السجل؟"):
            try:
                cursor = self.conn.cursor()
                cursor.execute("DELETE FROM subscriptions WHERE id=?", (self.selected_id,))
                self.conn.commit()
                messagebox.showinfo("نجاح", "تم حذف السجل بنجاح")
                self.load_table()
                self.clear_entries()
                self.selected_id = None
                self.update_total_amount()
            except Exception as e:
                messagebox.showerror("خطأ", str(e))
    
    def update_total_amount(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT COALESCE(SUM(total_amount), 0) FROM subscriptions")
        total = cursor.fetchone()[0]
        self.total_label.config(text=f"الإجمالي الكلي: {total:,.2f} د.ا")
    
    def setup_search_tab(self):
        frame = self.search_frame
        tk.Label(frame, text=f"الموظف المسؤول: {self.employee_name}", font=("Arial", 14, "bold"), fg="darkblue").pack(pady=8)
        
        date_frame = ttk.LabelFrame(frame, text="البحث حسب التاريخ", padding=10)
        date_frame.pack(fill=tk.X, padx=20, pady=8)
        tk.Label(date_frame, text="من:").grid(row=0, column=3, padx=5)
        self.from_date = DateEntry(date_frame, width=14, date_pattern='yyyy-mm-dd')
        self.from_date.grid(row=0, column=2, padx=5)
        tk.Label(date_frame, text="إلى:").grid(row=0, column=1, padx=5)
        self.to_date = DateEntry(date_frame, width=14, date_pattern='yyyy-mm-dd')
        self.to_date.grid(row=0, column=0, padx=5)
        self.to_date.set_date(datetime.now().date())
        
        ttk.Button(date_frame, text="بحث", command=self.search_by_date).grid(row=0, column=4, padx=10)
        ttk.Button(date_frame, text="إظهار الكل", command=self.show_all).grid(row=0, column=5, padx=5)
        
        self.search_total_label = tk.Label(frame, text="إجمالي التقرير: 0.00 د.ا", font=("Arial", 18, "bold"), fg="#006400")
        self.search_total_label.pack(pady=8)
        
        table_frame = ttk.LabelFrame(frame, text="نتائج البحث", padding=10)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=5)
        
        columns = ("التاريخ", "الاسم", "الحالة", "الإجراءات", "السابق", "الحالي", "الإجمالي")
        self.search_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=16)
        for col in columns:
            self.search_tree.heading(col, text=col)
            self.search_tree.column(col, width=150)
        self.search_tree.pack(fill=tk.BOTH, expand=True)
        
        ttk.Button(frame, text="تصدير النتائج إلى Excel", command=self.export_to_excel).pack(pady=10)
    
    def search_by_date(self):
        from_d = self.from_date.get()
        to_d = self.to_date.get()
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT s.date, e.full_name, s.subscriber_status, s.actions,
                   s.previous_deduction, s.current_deduction, s.total_amount
            FROM subscriptions s JOIN employees e ON s.employee_id = e.id
            WHERE s.date BETWEEN ? AND ? ORDER BY s.date DESC
        ''', (from_d, to_d))
        self.load_search_table(cursor.fetchall())
    
    def show_all(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT s.date, e.full_name, s.subscriber_status, s.actions,
                   s.previous_deduction, s.current_deduction, s.total_amount
            FROM subscriptions s JOIN employees e ON s.employee_id = e.id
            ORDER BY s.date DESC
        ''')
        self.load_search_table(cursor.fetchall())
    
    def load_search_table(self, records):
        for item in self.search_tree.get_children():
            self.search_tree.delete(item)
        total = 0
        for row in records:
            self.search_tree.insert("", tk.END, values=row)
            total += float(row[-1] or 0)
        self.search_total_label.config(text=f"إجمالي التقرير: {total:,.2f} د.ا")
    
    def export_to_excel(self):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                SELECT s.date, e.full_name, e.national_id, s.subscriber_status, s.actions,
                       s.previous_deduction, s.current_deduction, s.num_lines, s.details, s.total_amount
                FROM subscriptions s JOIN employees e ON s.employee_id = e.id
                ORDER BY s.date DESC
            ''')
            data = cursor.fetchall()
            df = pd.DataFrame(data, columns=["التاريخ", "الاسم", "الرقم الوطني", "الحالة", "الإجراءات",
                                             "الاقتطاع السابق", "الاقتطاع الحالي", "عدد الخطوط", "التفاصيل", "الإجمالي"])
            filename = f"تقرير_الاقتطاعات_{datetime.now().strftime('%Y-%m-%d')}.xlsx"
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name="الاقتطاعات", startrow=2)
                ws = writer.sheets["الاقتطاعات"]
                ws['A1'] = f"اسم الموظف المسؤول: {self.employee_name}"
                ws['A2'] = f"تاريخ التقرير: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            messagebox.showinfo("نجاح", f"تم التصدير بنجاح\n{filename}")
        except Exception as e:
            messagebox.showerror("خطأ", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = SubscriptionApp(root)
    root.mainloop()