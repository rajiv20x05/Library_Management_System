import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_NAME = Path("library.db")


class LibraryManagementSystem:
    def __init__(self):
        self.connection = sqlite3.connect(DB_NAME)
        self.connection.row_factory = sqlite3.Row
        self.create_tables()

    def create_tables(self):
        with self.connection:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS books (
                    book_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    category TEXT NOT NULL,
                    total_copies INTEGER NOT NULL CHECK(total_copies >= 0),
                    available_copies INTEGER NOT NULL CHECK(available_copies >= 0)
                )
            """)
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS issued_books (
                    issue_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL,
                    student_name TEXT NOT NULL,
                    issue_date TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    return_date TEXT,
                    FOREIGN KEY(book_id) REFERENCES books(book_id)
                )
            """)

    @staticmethod
    def required_input(prompt):
        while True:
            value = input(prompt).strip()
            if value:
                return value
            print("This field cannot be empty.")

    @staticmethod
    def positive_int(prompt):
        while True:
            try:
                value = int(input(prompt).strip())
                if value > 0:
                    return value
                print("Enter a number greater than zero.")
            except ValueError:
                print("Please enter a valid whole number.")

    def add_book(self):
        title = self.required_input("Book title: ")
        author = self.required_input("Author: ")
        category = self.required_input("Category: ")
        copies = self.positive_int("Number of copies: ")
        with self.connection:
            self.connection.execute(
                """INSERT INTO books
                   (title, author, category, total_copies, available_copies)
                   VALUES (?, ?, ?, ?, ?)""",
                (title, author, category, copies, copies)
            )
        print("Book added successfully.")

    def view_books(self):
        books = self.connection.execute(
            "SELECT * FROM books ORDER BY book_id"
        ).fetchall()
        if not books:
            print("No books found in the library.")
            return
        print("\n{:<6} {:<26} {:<20} {:<16} {:<10} {:<10}".format(
            "ID", "TITLE", "AUTHOR", "CATEGORY", "TOTAL", "AVAILABLE"
        ))
        print("-" * 92)
        for book in books:
            print("{:<6} {:<26} {:<20} {:<16} {:<10} {:<10}".format(
                book["book_id"], book["title"][:25], book["author"][:19],
                book["category"][:15], book["total_copies"],
                book["available_copies"]
            ))

    def search_book(self):
        keyword = self.required_input("Enter book title or author to search: ")
        pattern = f"%{keyword}%"
        books = self.connection.execute(
            """SELECT * FROM books
               WHERE title LIKE ? OR author LIKE ?
               ORDER BY title""",
            (pattern, pattern)
        ).fetchall()
        if not books:
            print("No matching books found.")
            return
        for book in books:
            print(
                f'ID: {book["book_id"]} | Title: {book["title"]} | '
                f'Author: {book["author"]} | Available: {book["available_copies"]}'
            )

    def issue_book(self):
        book_id = self.positive_int("Enter book ID to issue: ")
        book = self.connection.execute(
            "SELECT * FROM books WHERE book_id = ?", (book_id,)
        ).fetchone()
        if book is None:
            print("Book not found.")
            return
        if book["available_copies"] < 1:
            print("No copies are currently available.")
            return

        student = self.required_input("Student name: ")
        issue_day = date.today()
        due_day = issue_day + timedelta(days=14)

        with self.connection:
            self.connection.execute(
                """INSERT INTO issued_books
                   (book_id, student_name, issue_date, due_date)
                   VALUES (?, ?, ?, ?)""",
                (book_id, student, issue_day.isoformat(), due_day.isoformat())
            )
            self.connection.execute(
                """UPDATE books SET available_copies = available_copies - 1
                   WHERE book_id = ?""", (book_id,)
            )
        print(f"Book issued successfully. Due date: {due_day.isoformat()}")

    def return_book(self):
        issue_id = self.positive_int("Enter issue record ID to return: ")
        record = self.connection.execute(
            """SELECT * FROM issued_books
               WHERE issue_id = ? AND return_date IS NULL""",
            (issue_id,)
        ).fetchone()
        if record is None:
            print("Active issue record not found.")
            return

        with self.connection:
            self.connection.execute(
                "UPDATE issued_books SET return_date = ? WHERE issue_id = ?",
                (date.today().isoformat(), issue_id)
            )
            self.connection.execute(
                """UPDATE books SET available_copies = available_copies + 1
                   WHERE book_id = ?""", (record["book_id"],)
            )
        print("Book returned successfully.")

    def view_issued_books(self):
        records = self.connection.execute("""
            SELECT i.issue_id, b.title, i.student_name, i.issue_date,
                   i.due_date, i.return_date
            FROM issued_books i
            JOIN books b ON b.book_id = i.book_id
            ORDER BY i.issue_id DESC
        """).fetchall()
        if not records:
            print("No book issue records found.")
            return
        print("\n{:<8} {:<24} {:<20} {:<12} {:<12} {}".format(
            "ISSUE ID", "BOOK", "STUDENT", "ISSUED", "DUE", "RETURNED"
        ))
        print("-" * 96)
        for row in records:
            print("{:<8} {:<24} {:<20} {:<12} {:<12} {}".format(
                row["issue_id"], row["title"][:23], row["student_name"][:19],
                row["issue_date"], row["due_date"], row["return_date"] or "Not returned"
            ))

    def run(self):
        actions = {
            "1": self.add_book,
            "2": self.view_books,
            "3": self.search_book,
            "4": self.issue_book,
            "5": self.return_book,
            "6": self.view_issued_books
        }
        try:
            while True:
                print("\n===== LIBRARY MANAGEMENT SYSTEM =====")
                print("1. Add Book")
                print("2. View All Books")
                print("3. Search Book")
                print("4. Issue Book")
                print("5. Return Book")
                print("6. View Issued Books")
                print("7. Exit")
                choice = input("Enter your choice: ").strip()
                if choice == "7":
                    print("Thank you for using the Library Management System.")
                    break
                action = actions.get(choice)
                if action:
                    action()
                else:
                    print("Invalid choice. Please select 1-7.")
        finally:
            self.connection.close()


if __name__ == "__main__":
    LibraryManagementSystem().run()
