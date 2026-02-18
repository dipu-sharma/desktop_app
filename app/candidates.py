import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import center_toplevel_window
from app.custome_widget.tree_view import CTKTreeview
from models import candidates as candidates_db

class CandidatesWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.master.title("Candidate Management")
        center_toplevel_window(self.master, 1100, 650) # Adjusted size for more fields

        self.current_page = 1
        self.items_per_page = 15
        self.total_items = 0
        self.total_pages = 0
        self.search_query = ""

        self.setup_ui()
        self.load_candidates()

    def setup_ui(self):
        # Top Frame for Search and Toolbar
        top_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        top_frame.pack(fill="x", padx=10, pady=(10, 5))

        # Search
        ctk.CTkLabel(top_frame, text="Search:").pack(side="left", padx=(0, 5))
        self.search_var = ctk.StringVar()
        search_entry = ctk.CTkEntry(top_frame, textvariable=self.search_var, placeholder_text="Name, Email or Location", width=250)
        search_entry.pack(side="left", padx=(0, 10))
        search_entry.bind("<Return>", lambda e: self.perform_search())
        ctk.CTkButton(top_frame, text="Search", command=self.perform_search).pack(side="left", padx=(0, 5))
        ctk.CTkButton(top_frame, text="Clear", command=self.clear_search).pack(side="left")

        # Toolbar Buttons (right-aligned)
        toolbar_frame = ctk.CTkFrame(top_frame, fg_color="transparent")
        toolbar_frame.pack(side="right")
        ctk.CTkButton(toolbar_frame, text="Add", command=self.add_candidate).pack(side="left", padx=4)
        ctk.CTkButton(toolbar_frame, text="Edit", command=self.edit_candidate).pack(side="left", padx=4)
        ctk.CTkButton(toolbar_frame, text="Delete", command=self.delete_candidate).pack(side="left", padx=4)
        ctk.CTkButton(toolbar_frame, text="Refresh", command=lambda: self.load_candidates(1)).pack(side="left", padx=4)


        # Main content frame for Treeview
        content_frame = ctk.CTkFrame(self.master)
        content_frame.pack(fill="both", expand=True, padx=10, pady=5)

        column_widths = {
            "id": 40,
            "name": 150,
            "contact": 100,
            "email": 200,
            "location": 120,
            "experience": 80,
            "notice": 80,
            "ctc": 80,
            "ectc": 80,
            "created_at": 140
        }
        self.tree = CTKTreeview(
            content_frame,
            columns=(
                "id", "name", "contact", "email", "location",
                "experience", "notice", "ctc", "ectc", "created_at"
            ),
            show="headings",
            column_widths=column_widths,
        )
        self.tree.pack(fill="both", expand=True)

        # Pagination controls
        pagination_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        pagination_frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkButton(pagination_frame, text="Previous", command=self.go_to_previous_page).pack(side="left", padx=5)
        self.page_label = ctk.CTkLabel(pagination_frame, text="Page 1 of 1")
        self.page_label.pack(side="left", padx=5)
        ctk.CTkButton(pagination_frame, text="Next", command=self.go_to_next_page).pack(side="left", padx=5)


    def load_candidates(self, page_number=None):
        if page_number:
            self.current_page = max(1, page_number)
        
        self.search_query = self.search_var.get().strip()
        
        # Count total items for pagination
        total_count_result = candidates_db.count_candidates(self.search_query)
        if isinstance(total_count_result, dict) and "error" in total_count_result:
            CTkMessagebox(title="DB Error", message=f"Failed to count candidates: {total_count_result['error']}", icon="cancel")
            return
        self.total_items = total_count_result
        self.total_pages = (self.total_items + self.items_per_page - 1) // self.items_per_page
        self.total_pages = max(1, self.total_pages) # Ensure at least 1 page

        # Adjust current page if it exceeds total pages after data changes (e.g., deletion)
        if self.current_page > self.total_pages:
            self.current_page = self.total_pages
        
        offset = (self.current_page - 1) * self.items_per_page
        limit = self.items_per_page

        self.tree._data = []
        self.tree.refresh_view()

        candidates_data = candidates_db.get_candidates(self.search_query, limit, offset)
        if isinstance(candidates_data, dict) and "error" in candidates_data:
            CTkMessagebox(title="DB Error", message=f"Failed to load candidates: {candidates_data['error']}", icon="cancel")
            return

        for c in candidates_data:
            self.tree.insert(
                "",
                ctk.END,
                values=(
                    c["id"],
                    c["candidate_name"],
                    c.get("contact", ""),
                    c.get("email", ""),
                    c.get("location", ""),
                    c.get("experience_years", 0),
                    c.get("notice_period_days", 0),
                    c.get("ctc", 0.0),
                    c.get("ectc", 0.0),
                    c.get("created_at", "")
                ),
            )
        self.tree.refresh_view()
        self.page_label.configure(text=f"Page {self.current_page} of {self.total_pages}")


    def perform_search(self):
        self.load_candidates(1) # Go to first page on new search

    def clear_search(self):
        self.search_var.set("")
        self.load_candidates(1) # Go to first page after clearing search


    def go_to_previous_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.load_candidates()

    def go_to_next_page(self):
        if self.current_page < self.total_pages:
            self.current_page += 1
            self.load_candidates()

    def _get_selected_candidate_id(self):
        sel = self.tree.selection()
        if not sel:
            return None
        return int(self.tree.item(sel[0], "values")[0])

    # CRUD Operations
    def add_candidate(self):
        self._candidate_form_dialog("Add Candidate")

    def edit_candidate(self):
        cid = self._get_selected_candidate_id()
        if cid is None:
            CTkMessagebox(title="Candidate Management", message="Select a candidate to edit.", icon="warning")
            return
        self._candidate_form_dialog("Edit Candidate", cid)

    def delete_candidate(self):
        cid = self._get_selected_candidate_id()
        if cid is None:
            CTkMessagebox(title="Candidate Management", message="Select a candidate to delete.", icon="warning")
            return
        
        msg_box = CTkMessagebox(
            title="Confirm Delete",
            message="Are you sure you want to delete this candidate?",
            option_1="No",
            option_2="Yes",
            icon="question"
        )
        if msg_box.get() == "Yes":
            result = candidates_db.delete_candidate(cid)
            if isinstance(result, dict) and "error" in result:
                CTkMessagebox(title="Error", message=f"Failed to delete candidate: {result['error']}", icon="cancel")
            else:
                CTkMessagebox(title="Success", message="Candidate deleted successfully.")
                self.load_candidates()

    def _candidate_form_dialog(self, title, candidate_id=None):
        data = {
            "candidate_name": "",
            "contact": "",
            "email": "",
            "location": "",
            "experience_years": 0,
            "notice_period_days": 0,
            "ctc": 0.0,
            "ectc": 0.0,
        }
        if candidate_id:
            candidate = candidates_db.get_candidate_by_id(candidate_id)
            if isinstance(candidate, dict) and "error" in candidate:
                CTkMessagebox(title="Error", message=f"Failed to retrieve candidate: {candidate['error']}", icon="cancel")
                return
            if candidate:
                data.update(candidate)

        win = ctk.CTkToplevel(self.master)
        win.title(title)
        center_toplevel_window(win, 550, 600)
        
        form_frame = ctk.CTkFrame(win, fg_color="transparent")
        form_frame.pack(fill="both", expand=True, padx=20, pady=20)
        form_frame.columnconfigure(1, weight=1)

        entries = {}
        fields_info = [
            ("Candidate Name", "candidate_name", "entry"),
            ("Contact", "contact", "entry"),
            ("Email", "email", "entry"),
            ("Location", "location", "entry"),
            ("Experience (Years)", "experience_years", "entry"),
            ("Notice Period (Days)", "notice_period_days", "entry"),
            ("Current CTC", "ctc", "entry"),
            ("Expected CTC", "ectc", "entry"),
        ]

        for i, (label_text, db_key, widget_type) in enumerate(fields_info):
            ctk.CTkLabel(form_frame, text=label_text).grid(row=i, column=0, sticky="w", padx=5, pady=5)
            ent = ctk.CTkEntry(form_frame, width=250)
            ent.grid(row=i, column=1, sticky="ew", padx=5, pady=5)
            ent.insert(0, str(data.get(db_key, "") or ""))
            entries[db_key] = ent
        
        def save_action():
            vals = {k: entries[k].get().strip() for k in entries}

            # Validation
            if not vals["candidate_name"]:
                CTkMessagebox(title="Validation", message="Candidate Name is required.", icon="cancel")
                return
            if not vals["email"]:
                CTkMessagebox(title="Validation", message="Email is required.", icon="cancel")
                return
            
            try:
                vals["experience_years"] = int(vals["experience_years"]) if vals["experience_years"] else 0
                vals["notice_period_days"] = int(vals["notice_period_days"]) if vals["notice_period_days"] else 0
                vals["ctc"] = float(vals["ctc"]) if vals["ctc"] else 0.0
                vals["ectc"] = float(vals["ectc"]) if vals["ectc"] else 0.0
            except ValueError:
                CTkMessagebox(title="Validation", message="Experience, Notice Period, CTC, and ECTC must be numbers.", icon="cancel")
                return

            if candidate_id:
                result = candidates_db.update_candidate(
                    candidate_id, vals["candidate_name"], vals["contact"], vals["email"], 
                    vals["location"], vals["experience_years"], vals["notice_period_days"], 
                    vals["ctc"], vals["ectc"]
                )
                if isinstance(result, dict) and "error" in result:
                    CTkMessagebox(title="Error", message=f"Failed to update candidate: {result['error']}", icon="cancel")
                    return
                CTkMessagebox(title="Success", message="Candidate updated successfully.")
            else:
                result = candidates_db.add_candidate(
                    vals["candidate_name"], vals["contact"], vals["email"], 
                    vals["location"], vals["experience_years"], vals["notice_period_days"], 
                    vals["ctc"], vals["ectc"]
                )
                if isinstance(result, dict) and "error" in result:
                    CTkMessagebox(title="Error", message=f"Failed to add candidate: {result['error']}", icon="cancel")
                    return
                CTkMessagebox(title="Success", message="Candidate added successfully.")
            
            win.destroy()
            self.load_candidates()

        button_frame = ctk.CTkFrame(win, fg_color="transparent")
        button_frame.pack(fill="x", padx=20, pady=(0, 20))
        ctk.CTkButton(button_frame, text="Cancel", command=win.destroy).pack(side="right", padx=5)
        ctk.CTkButton(button_frame, text="Save", command=save_action).pack(side="right")
