# Google Forms Integrated Roll Call System
import re
import json
import os
import csv
from datetime import datetime
from typing import List, Dict, Optional, Union, Tuple
import pandas as pd

class GoogleFormsRollCallManager:
    """Enhanced roll call manager with Google Forms integration"""
    
    def __init__(self, config_file: str = "roll_call_config.json"):
        self.config_file = config_file
        self.master_roster = {}  # Changed to dict: {roll_number: full_name}
        self.attendance_history = {}
        self.current_session = None
        self.google_forms_patterns = [
            # Common Google Forms response patterns
            r'^(.+?)\s+(\d{2,4})$',  # "First Last RollNumber"
            r'^(\d{2,4})\s+(.+?)$',  # "RollNumber First Last"
            r'^(.+?)\s*[\-\,\|]\s*(\d{2,4})$',  # "First Last - RollNumber"
            r'^(\d{2,4})\s*[\-\,\|]\s*(.+?)$',  # "RollNumber - First Last"
        ]
        self.load_configuration()
    
    def load_configuration(self):
        """Load configuration from file or create default"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.master_roster = config.get('master_roster', {})
                    self.attendance_history = config.get('attendance_history', {})
            else:
                self.create_default_config()
        except Exception as e:
            print(f"Error loading config: {e}. Using defaults.")
            self.create_default_config()
    
    def create_default_config(self):
        """Create default configuration"""
        self.master_roster = {}
        self.attendance_history = {}
        self.save_configuration()
    
    def save_configuration(self):
        """Save current state"""
        config = {
            'master_roster': self.master_roster,
            'attendance_history': self.attendance_history,
            'last_updated': datetime.now().isoformat()
        }
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
    
    def parse_google_forms_data(self, form_data: str, data_type: str = "responses") -> List[Dict[str, str]]:
        """Parse Google Forms data with multiple format support"""
        students = []
        lines = form_data.strip().split('\n')
        
        print(f"🔍 Parsing {len(lines)} lines of Google Forms data...")
        
        for i, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue
            
            # Skip headers or timestamps
            if any(header in line.lower() for header in ['timestamp', 'email', 'name', 'roll', 'student']):
                continue
            
            student_info = self.extract_student_info(line)
            if student_info:
                students.append(student_info)
                print(f"✅ Line {i}: {student_info['full_name']} ({student_info['roll_number']})")
            else:
                print(f"⚠️ Line {i}: Could not parse '{line[:50]}...'")
        
        return students
    
    def extract_student_info(self, line: str) -> Optional[Dict[str, str]]:
        """Extract student information from a single line using multiple patterns"""
        line = line.strip()
        
        # Try each pattern
        for pattern in self.google_forms_patterns:
            match = re.match(pattern, line)
            if match:
                group1, group2 = match.groups()
                
                # Determine which group is the roll number
                if group1.isdigit():
                    roll_number = group1.zfill(3)
                    full_name = group2.strip()
                elif group2.isdigit():
                    roll_number = group2.zfill(3)
                    full_name = group1.strip()
                else:
                    continue
                
                # Clean up the name
                full_name = self.clean_student_name(full_name)
                
                if full_name and len(roll_number) >= 2:
                    return {
                        'roll_number': roll_number,
                        'full_name': full_name,
                        'first_name': self.extract_first_name(full_name),
                        'last_name': self.extract_last_name(full_name)
                    }
        
        # Try alternative patterns for CSV data
        if ',' in line:
            return self.parse_csv_line(line)
        
        return None
    
    def parse_csv_line(self, line: str) -> Optional[Dict[str, str]]:
        """Parse CSV format from Google Forms export"""
        try:
            # Split by comma and clean
            parts = [part.strip().strip('"') for part in line.split(',')]
            
            # Look for roll number in any part
            roll_number = None
            name_parts = []
            
            for part in parts:
                if part.isdigit() and 2 <= len(part) <= 4:
                    roll_number = part.zfill(3)
                elif part and not any(char in part for char in ['@', '.com', ':', 'AM', 'PM']):
                    # Not email or timestamp
                    name_parts.append(part)
            
            if roll_number and name_parts:
                full_name = ' '.join(name_parts)
                full_name = self.clean_student_name(full_name)
                
                return {
                    'roll_number': roll_number,
                    'full_name': full_name,
                    'first_name': self.extract_first_name(full_name),
                    'last_name': self.extract_last_name(full_name)
                }
        except Exception as e:
            print(f"Error parsing CSV line: {e}")
        
        return None
    
    def clean_student_name(self, name: str) -> str:
        """Clean and standardize student names"""
        # Remove extra whitespace and special characters
        name = re.sub(r'\s+', ' ', name.strip())
        # Remove common prefixes/suffixes
        name = re.sub(r'^(Mr\.?|Ms\.?|Miss\.?|Mrs\.?)\s+', '', name, flags=re.IGNORECASE)
        # Capitalize properly
        name = ' '.join(word.capitalize() for word in name.split())
        return name
    
    def extract_first_name(self, full_name: str) -> str:
        """Extract first name from full name"""
        parts = full_name.split()
        return parts[0] if parts else ""
    
    def extract_last_name(self, full_name: str) -> str:
        """Extract last name from full name"""
        parts = full_name.split()
        return parts[-1] if len(parts) > 1 else ""
    
    def import_google_forms_csv(self, csv_file: str) -> Dict:
        """Import Google Forms responses from CSV file"""
        try:
            print(f"📁 Reading CSV file: {csv_file}")
            
            # Try to read with pandas first
            try:
                df = pd.read_csv(csv_file)
                print(f"📊 CSV Structure detected:")
                print(f"   Columns: {list(df.columns)}")
                print(f"   Rows: {len(df)}")
                
                # Convert to text format for processing
                form_data = ""
                for _, row in df.iterrows():
                    # Combine all non-timestamp columns
                    row_data = []
                    for col, val in row.items():
                        if pd.notna(val) and 'timestamp' not in col.lower():
                            row_data.append(str(val))
                    form_data += ' '.join(row_data) + '\n'
                
            except Exception:
                # Fallback: read as plain text
                with open(csv_file, 'r', encoding='utf-8') as f:
                    form_data = f.read()
            
            # Parse the data
            students = self.parse_google_forms_data(form_data, "csv")
            
            if students:
                # Process attendance
                session_name = f"GoogleForms_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                session_data = self.process_students_attendance(students, session_name)
                return session_data
            else:
                return {'error': 'No valid student data found in CSV'}
                
        except FileNotFoundError:
            return {'error': f'File {csv_file} not found'}
        except Exception as e:
            return {'error': f'Error reading CSV: {str(e)}'}
    
    def process_students_attendance(self, students: List[Dict[str, str]], session_name: str) -> Dict:
        """Process student attendance data and create session"""
        self.current_session = session_name
        
        # Extract roll numbers and create mappings
        present_students = []
        name_mapping = {}
        
        for student in students:
            roll = student['roll_number']
            present_students.append(roll)
            name_mapping[roll] = student['full_name']
            
            # Add to master roster if not exists
            if roll not in self.master_roster:
                self.master_roster[roll] = student['full_name']
        
        # Sort present students
        present_students.sort(key=int)
        
        # Find absentees
        absentees = self.find_absentees_from_roster(present_students)
        
        # Calculate stats
        attendance_stats = self.calculate_attendance_stats(present_students, absentees)
        
        # Create session data
        session_data = {
            'timestamp': datetime.now().isoformat(),
            'source': 'Google Forms',
            'present': present_students,
            'absent': absentees,
            'name_mapping': name_mapping,
            'stats': attendance_stats,
            'total_expected': len(self.master_roster),
            'total_present': len(present_students),
            'detailed_students': students
        }
        
        # Save to history
        self.attendance_history[session_name] = session_data
        self.save_configuration()
        
        return session_data
    
    def find_absentees_from_roster(self, present_students: List[str]) -> List[str]:
        """Find absent students from master roster"""
        present_set = set(present_students)
        all_students = set(self.master_roster.keys())
        absentees = all_students - present_set
        return sorted(list(absentees), key=int)
    
    def calculate_attendance_stats(self, present: List[str], absent: List[str]) -> Dict:
        """Calculate attendance statistics"""
        total_expected = len(self.master_roster)
        total_present = len(present)
        total_absent = len(absent)
        
        attendance_percentage = (total_present / total_expected * 100) if total_expected > 0 else 0
        
        return {
            'attendance_percentage': round(attendance_percentage, 2),
            'total_expected': total_expected,
            'total_present': total_present,
            'total_absent': total_absent,
            'is_good_attendance': attendance_percentage >= 75,
            'status': 'Excellent' if attendance_percentage >= 90 else 
                     'Good' if attendance_percentage >= 75 else 
                     'Needs Improvement'
        }
    
    def display_ordered_attendance_list(self, session_data: Dict, order_by: str = "roll"):
        """Display attendance list in various orders"""
        students = session_data.get('detailed_students', [])
        present = session_data.get('present', [])
        name_mapping = session_data.get('name_mapping', {})
        
        print(f"\n📋 ATTENDANCE LIST - Ordered by {order_by.title()}")
        print("=" * 70)
        
        if order_by.lower() == "roll":
            # Order by roll number
            ordered_students = sorted(students, key=lambda x: int(x['roll_number']))
        elif order_by.lower() == "name" or order_by.lower() == "firstname":
            # Order by first name
            ordered_students = sorted(students, key=lambda x: x['first_name'].lower())
        elif order_by.lower() == "lastname":
            # Order by last name
            ordered_students = sorted(students, key=lambda x: x['last_name'].lower())
        else:
            ordered_students = students
        
        # Display header
        print(f"{'#':>3} {'Roll':>6} {'Status':>8} {'Full Name':<30} {'First Name':<15} {'Last Name':<15}")
        print("-" * 70)
        
        for i, student in enumerate(ordered_students, 1):
            roll = student['roll_number']
            status = "✅ Present" if roll in present else "❌ Absent"
            first_name = student['first_name']
            last_name = student['last_name']
            full_name = student['full_name']
            
            print(f"{i:>3} {roll:>6} {status:>8} {full_name:<30} {first_name:<15} {last_name:<15}")
        
        # Show absent students from master roster
        absent_from_roster = [roll for roll in self.master_roster.keys() 
                             if roll not in [s['roll_number'] for s in students]]
        
        if absent_from_roster:
            print("\n❌ Additional Absent Students (from master roster):")
            for roll in sorted(absent_from_roster, key=int):
                name = self.master_roster[roll]
                print(f"    {roll}: {name}")
    
    def interactive_google_forms_mode(self):
        """Enhanced interactive mode with Google Forms support"""
        print("🎓 Google Forms Integrated Roll Call Manager")
        print("=" * 60)
        
        while True:
            print("\n📋 Available Actions:")
            print("1. Import Google Forms CSV")
            print("2. Paste Google Forms Response Data")
            print("3. Process Live Attendance (Manual)")
            print("4. Add Students to Master Roster")
            print("5. View Master Roster (with names)")
            print("6. View Last Session (Ordered Display)")
            print("7. View Attendance History")
            print("8. Export Session Data")
            print("9. Show Sample Google Forms Format")
            print("0. Exit")
            
            choice = input("\n🔹 Enter your choice: ").strip()
            
            try:
                if choice == '1':
                    self.handle_csv_import()
                elif choice == '2':
                    self.handle_forms_paste()
                elif choice == '3':
                    self.handle_manual_attendance()
                elif choice == '4':
                    self.handle_add_students_with_names()
                elif choice == '5':
                    self.display_master_roster_with_names()
                elif choice == '6':
                    self.handle_ordered_display()
                elif choice == '7':
                    self.display_attendance_history()
                elif choice == '8':
                    self.export_session()
                elif choice == '9':
                    self.show_google_forms_format()
                elif choice == '0':
                    print("👋 Goodbye! Configuration saved automatically.")
                    break
                else:
                    print("❌ Invalid choice. Please try again.")
                    
            except KeyboardInterrupt:
                print("\n\n👋 Exiting... Configuration saved.")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
    
    def handle_csv_import(self):
        """Handle CSV import from Google Forms"""
        print("\n📁 Import Google Forms CSV")
        csv_file = input("Enter CSV file path: ").strip().strip('"')
        
        if not csv_file:
            print("❌ No file specified.")
            return
        
        result = self.import_google_forms_csv(csv_file)
        
        if 'error' in result:
            print(f"❌ {result['error']}")
        else:
            print("✅ CSV imported successfully!")
            self.display_session_results(result)
    
    def handle_forms_paste(self):
        """Handle pasting Google Forms response data"""
        print("\n📝 Paste Google Forms Response Data")
        print("Supported formats:")
        print("  • FirstName LastName RollNumber")
        print("  • RollNumber FirstName LastName") 
        print("  • FirstName LastName - RollNumber")
        print("  • CSV format from Google Forms export")
        print("\nEnter 'END' on a new line when finished:\n")
        
        lines = []
        while True:
            line = input()
            if line.strip().upper() == 'END':
                break
            lines.append(line)
        
        form_data = '\n'.join(lines)
        students = self.parse_google_forms_data(form_data)
        
        if students:
            session_name = input("\n🏷️ Enter session name (or press Enter for auto-generated): ").strip()
            if not session_name:
                session_name = f"Manual_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            session_data = self.process_students_attendance(students, session_name)
            self.display_session_results(session_data)
        else:
            print("❌ No valid student data found.")
    
    def handle_add_students_with_names(self):
        """Handle adding students with names to master roster"""
        print("\n➕ Add Students with Names to Master Roster")
        print("Format: FirstName LastName RollNumber (one per line)")
        print("Enter 'END' on a new line when finished:\n")
        
        lines = []
        while True:
            line = input()
            if line.strip().upper() == 'END':
                break
            lines.append(line)
        
        form_data = '\n'.join(lines)
        students = self.parse_google_forms_data(form_data)
        
        added_count = 0
        for student in students:
            roll = student['roll_number']
            name = student['full_name']
            
            if roll not in self.master_roster:
                self.master_roster[roll] = name
                print(f"✅ Added: {roll} - {name}")
                added_count += 1
            else:
                print(f"⚠️ Already exists: {roll} - {self.master_roster[roll]}")
        
        if added_count > 0:
            self.save_configuration()
            print(f"\n✅ Successfully added {added_count} students to master roster.")
    
    def display_master_roster_with_names(self):
        """Display master roster with full names"""
        print(f"\n📚 Master Roster ({len(self.master_roster)} students):")
        print("-" * 50)
        
        if not self.master_roster:
            print("  No students in roster. Add some students first.")
            return
        
        # Sort by roll number
        sorted_roster = sorted(self.master_roster.items(), key=lambda x: int(x[0]))
        
        print(f"{'#':>3} {'Roll':>6} {'Full Name':<35}")
        print("-" * 50)
        
        for i, (roll, name) in enumerate(sorted_roster, 1):
            print(f"{i:>3} {roll:>6} {name:<35}")
    
    def handle_ordered_display(self):
        """Handle ordered display of last session"""
        if not self.attendance_history:
            print("❌ No session data available.")
            return
        
        latest_session = list(self.attendance_history.keys())[-1]
        session_data = self.attendance_history[latest_session]
        
        print("\n📊 Display Options:")
        print("1. Order by Roll Number")
        print("2. Order by First Name")
        print("3. Order by Last Name")
        
        choice = input("Choose ordering (1-3): ").strip()
        
        order_mapping = {'1': 'roll', '2': 'firstname', '3': 'lastname'}
        order_by = order_mapping.get(choice, 'roll')
        
        self.display_ordered_attendance_list(session_data, order_by)
    
    def show_google_forms_format(self):
        """Show sample Google Forms formats"""
        print("\n📋 Sample Google Forms Response Formats:")
        print("=" * 50)
        print("✅ Supported Formats:")
        print("  1. John Doe 045")
        print("  2. 045 John Doe")
        print("  3. John Doe - 045")
        print("  4. 045 - John Doe")
        print("  5. John,Doe,045 (CSV format)")
        print("  6. 2024-01-20 10:30:00,john@email.com,John Doe,045")
        print("\n❌ Formats to Avoid:")
        print("  • Missing roll numbers")
        print("  • Special characters in names")
        print("  • Inconsistent separators")
    
    def display_session_results(self, session_data: Dict):
        """Display comprehensive session results"""
        print("\n" + "="*70)
        print("📊 GOOGLE FORMS ATTENDANCE ANALYSIS")
        print("="*70)
        
        stats = session_data['stats']
        print(f"📅 Session: {self.current_session}")
        print(f"🕐 Time: {datetime.fromisoformat(session_data['timestamp']).strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📱 Source: {session_data.get('source', 'Manual')}")
        print(f"👥 Present: {stats['total_present']}/{stats['total_expected']} students")
        print(f"📈 Attendance: {stats['attendance_percentage']}%")
        print(f"🏆 Status: {stats['status']}")
        
        # Ask for display preference
        print(f"\n📋 Would you like to see the detailed list?")
        show_details = input("Show detailed attendance list? (y/n): ").lower().strip()
        
        if show_details == 'y':
            print("\n📊 Choose display order:")
            print("1. Roll Number")
            print("2. First Name") 
            print("3. Last Name")
            
            choice = input("Choose (1-3, default=1): ").strip() or '1'
            order_mapping = {'1': 'roll', '2': 'firstname', '3': 'lastname'}
            order_by = order_mapping.get(choice, 'roll')
            
            self.display_ordered_attendance_list(session_data, order_by)
    
    def display_attendance_history(self):
        """Display attendance history"""
        print(f"\n📊 Attendance History ({len(self.attendance_history)} sessions):")
        
        if not self.attendance_history:
            print("  No attendance history available.")
            return
        
        for session_name, session_data in list(self.attendance_history.items())[-5:]:
            timestamp = datetime.fromisoformat(session_data['timestamp']).strftime('%Y-%m-%d %H:%M')
            stats = session_data['stats']
            source = session_data.get('source', 'Manual')
            
            print(f"\n  📅 {session_name} ({timestamp})")
            print(f"     Source: {source}")
            print(f"     Present: {stats['total_present']}/{stats['total_expected']} ({stats['attendance_percentage']}%)")
            print(f"     Status: {stats['status']}")
    
    def export_session(self):
        """Export session data"""
        if not self.attendance_history:
            print("❌ No session data to export.")
            return
        
        latest_session = list(self.attendance_history.keys())[-1]
        session_data = self.attendance_history[latest_session]
        
        # Export as CSV
        filename = f"attendance_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow(['Roll Number', 'Full Name', 'First Name', 'Last Name', 'Status'])
            
            # Write present students
            if 'detailed_students' in session_data:
                for student in sorted(session_data['detailed_students'], key=lambda x: int(x['roll_number'])):
                    writer.writerow([
                        student['roll_number'],
                        student['full_name'],
                        student['first_name'],
                        student['last_name'],
                        'Present'
                    ])
            
            # Write absent students
            for roll in session_data.get('absent', []):
                name = self.master_roster.get(roll, 'Unknown')
                first_name = self.extract_first_name(name)
                last_name = self.extract_last_name(name)
                writer.writerow([roll, name, first_name, last_name, 'Absent'])
        
        print(f"✅ Session data exported to: {filename}")


# ==================== MAIN EXECUTION ====================
def main():
    """Main function for Google Forms integrated system"""
    print("🚀 Starting Google Forms Roll Call Manager...")
    
    # Create manager
    manager = GoogleFormsRollCallManager()
    
    # Check if first run
    if not manager.master_roster:
        print("\n🔧 First time setup detected!")
        print("You can:")
        print("1. Import a Google Forms CSV file")
        print("2. Manually add students")
        print("3. Use demo data for testing")
        
        choice = input("Choose option (1-3): ").strip()
        
        if choice == '3':
            # Demo data
            demo_students = [
                {'roll_number': '001', 'full_name': 'Alice Johnson', 'first_name': 'Alice', 'last_name': 'Johnson'},
                {'roll_number': '002', 'full_name': 'Bob Smith', 'first_name': 'Bob', 'last_name': 'Smith'},
                {'roll_number': '012', 'full_name': 'Charlie Brown', 'first_name': 'Charlie', 'last_name': 'Brown'},
            ]
            
            for student in demo_students:
                manager.master_roster[student['roll_number']] = student['full_name']
            
            manager.save_configuration()
            print("✅ Demo data loaded!")
    
    # Start interactive mode
    manager.interactive_google_forms_mode()


if __name__ == "__main__":
    # Install required packages if needed
    try:
        import pandas as pd
    except ImportError:
        print("⚠️ pandas not found. Installing...")
        os.system("pip install pandas")
        import pandas as pd
    
    main()