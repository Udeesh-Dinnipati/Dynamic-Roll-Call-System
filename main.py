# Dynamic Online Class Roll Call System
import re
import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Union

class DynamicRollCallManager:
    """A dynamic roll call management system that adapts to real-time data"""
    
    def __init__(self, config_file: str = "roll_call_config.json"):
        self.config_file = config_file
        self.master_roster = []
        self.attendance_history = {}
        self.current_session = None
        self.load_configuration()
    
    def load_configuration(self):
        """Dynamically load configuration from file or create default"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.master_roster = config.get('master_roster', [])
                    self.attendance_history = config.get('attendance_history', {})
            else:
                self.create_default_config()
        except Exception as e:
            print(f"Error loading config: {e}. Using defaults.")
            self.create_default_config()
    
    def create_default_config(self):
        """Create default configuration dynamically"""
        self.master_roster = []
        self.attendance_history = {}
        self.save_configuration()
    
    def save_configuration(self):
        """Save current state dynamically"""
        config = {
            'master_roster': self.master_roster,
            'attendance_history': self.attendance_history,
            'last_updated': datetime.now().isoformat()
        }
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
    
    def add_students_dynamically(self, students: Union[List[str], str]):
        """Dynamically add students to master roster"""
        if isinstance(students, str):
            students = [students]
        
        for student in students:
            if student not in self.master_roster:
                self.master_roster.append(student)
                print(f"✅ Added student: {student}")
            else:
                print(f"⚠️ Student {student} already exists")
        
        self.master_roster.sort(key=lambda x: int(x))
        self.save_configuration()
    
    def remove_students_dynamically(self, students: Union[List[str], str]):
        """Dynamically remove students from master roster"""
        if isinstance(students, str):
            students = [students]
        
        for student in students:
            if student in self.master_roster:
                self.master_roster.remove(student)
                print(f"❌ Removed student: {student}")
            else:
                print(f"⚠️ Student {student} not found")
        
        self.save_configuration()
    
    def process_live_attendance(self, attendee_data: str, session_name: str = None) -> Dict:
        """Process attendance data in real-time with dynamic analysis"""
        if not session_name:
            session_name = f"Session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        self.current_session = session_name
        
        # Extract data dynamically
        present_students = self.extract_roll_numbers_robust(attendee_data)
        name_mapping = self.create_name_roll_map(attendee_data)
        absentees = self.find_absentees_dynamic(present_students)
        
        # Dynamic analysis
        attendance_stats = self.calculate_dynamic_stats(present_students, absentees)
        
        # Store in history
        session_data = {
            'timestamp': datetime.now().isoformat(),
            'present': present_students,
            'absent': absentees,
            'name_mapping': name_mapping,
            'stats': attendance_stats,
            'total_expected': len(self.master_roster),
            'total_present': len(present_students)
        }
        
        self.attendance_history[session_name] = session_data
        self.save_configuration()
        
        return session_data
    
    def extract_roll_numbers_robust(self, attendee_data: str) -> List[str]:
        """Dynamically extract roll numbers with adaptive parsing"""
        lines = attendee_data.strip().split('\n')
        roll_numbers = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Dynamic pattern matching for various formats
            patterns = [
                r'\b(\d{2,4})\b$',  # Roll number at end
                r'\b(\d{2,4})\b',   # Any roll number pattern
                r'(\d+)$'           # Any digits at end
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, line)
                if matches:
                    potential_roll = matches[-1]  # Take the last match
                    if potential_roll.isdigit() and 1 <= len(potential_roll) <= 4:
                        formatted_roll = potential_roll.zfill(3)
                        if formatted_roll not in roll_numbers:
                            roll_numbers.append(formatted_roll)
                        break
        
        return sorted(roll_numbers, key=int)
    
    def create_name_roll_map(self, attendee_data: str) -> Dict[str, str]:
        """Dynamically create name-roll mapping with adaptive parsing"""
        lines = attendee_data.strip().split('\n')
        name_roll_map = {}
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Dynamic name extraction
            words = line.split()
            if len(words) < 2:
                continue
            
            # Try to find roll number
            roll_candidates = [word for word in words if word.isdigit() and 1 <= len(word) <= 4]
            if roll_candidates:
                roll_number = roll_candidates[-1].zfill(3)
                # Extract name (everything except the roll number)
                name_words = [word for word in words if word != roll_candidates[-1]]
                full_name = ' '.join(name_words)
                
                if full_name:  # Only add if name exists
                    name_roll_map[roll_number] = full_name
        
        return dict(sorted(name_roll_map.items(), key=lambda x: int(x[0])))
    
    def find_absentees_dynamic(self, present_students: List[str]) -> List[str]:
        """Dynamically find absentees based on current roster"""
        present_set = set(present_students)
        master_set = set(roll.zfill(3) for roll in self.master_roster)
        absentees = master_set - present_set
        return sorted(list(absentees), key=int)
    
    def calculate_dynamic_stats(self, present: List[str], absent: List[str]) -> Dict:
        """Calculate real-time attendance statistics"""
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
    
    def get_attendance_trends(self, days: int = 7) -> Dict:
        """Dynamic analysis of attendance trends"""
        recent_sessions = list(self.attendance_history.items())[-days:]
        
        if not recent_sessions:
            return {'error': 'No attendance data available'}
        
        trend_data = {
            'sessions_analyzed': len(recent_sessions),
            'average_attendance': 0,
            'attendance_trend': [],
            'frequent_absentees': {},
            'perfect_attendance': []
        }
        
        # Calculate trends
        total_attendance = 0
        absentee_count = {}
        
        for session_name, session_data in recent_sessions:
            attendance_pct = session_data['stats']['attendance_percentage']
            total_attendance += attendance_pct
            trend_data['attendance_trend'].append({
                'session': session_name,
                'percentage': attendance_pct
            })
            
            # Count absences
            for absent_student in session_data['absent']:
                absentee_count[absent_student] = absentee_count.get(absent_student, 0) + 1
        
        trend_data['average_attendance'] = round(total_attendance / len(recent_sessions), 2)
        trend_data['frequent_absentees'] = {k: v for k, v in absentee_count.items() if v > len(recent_sessions) * 0.3}
        
        return trend_data
    
    def interactive_mode(self):
        """Interactive dynamic roll call system"""
        print("🎓 Dynamic Roll Call Manager - Interactive Mode")
        print("=" * 60)
        
        while True:
            print("\n📋 Available Actions:")
            print("1. Process Live Attendance")
            print("2. Add Students to Roster")
            print("3. Remove Students from Roster")
            print("4. View Master Roster")
            print("5. View Attendance History")
            print("6. Get Attendance Trends")
            print("7. Import Attendance Data from File")
            print("8. Export Current Session")
            print("0. Exit")
            
            choice = input("\n🔹 Enter your choice: ").strip()
            
            try:
                if choice == '1':
                    self.handle_live_attendance()
                elif choice == '2':
                    self.handle_add_students()
                elif choice == '3':
                    self.handle_remove_students()
                elif choice == '4':
                    self.display_master_roster()
                elif choice == '5':
                    self.display_attendance_history()
                elif choice == '6':
                    self.display_trends()
                elif choice == '7':
                    self.import_from_file()
                elif choice == '8':
                    self.export_session()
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
    
    def handle_live_attendance(self):
        """Handle live attendance input"""
        print("\n📝 Enter Attendance Data (Paste from Google Meet)")
        print("Format: FirstName LastName RollNumber")
        print("Enter 'END' on a new line when finished:\n")
        
        lines = []
        while True:
            line = input()
            if line.strip().upper() == 'END':
                break
            lines.append(line)
        
        attendee_data = '\n'.join(lines)
        session_name = input("\n🏷️ Enter session name (or press Enter for auto-generated): ").strip()
        
        if not session_name:
            session_name = None
        
        result = self.process_live_attendance(attendee_data, session_name)
        self.display_session_results(result)
    
    def handle_add_students(self):
        """Handle adding students dynamically"""
        print("\n➕ Add Students to Master Roster")
        students_input = input("Enter roll numbers (comma-separated): ").strip()
        
        if students_input:
            students = [s.strip().zfill(3) for s in students_input.split(',')]
            self.add_students_dynamically(students)
    
    def handle_remove_students(self):
        """Handle removing students dynamically"""
        print("\n➖ Remove Students from Master Roster")
        students_input = input("Enter roll numbers to remove (comma-separated): ").strip()
        
        if students_input:
            students = [s.strip().zfill(3) for s in students_input.split(',')]
            self.remove_students_dynamically(students)
    
    def display_master_roster(self):
        """Display current master roster"""
        print(f"\n📚 Master Roster ({len(self.master_roster)} students):")
        if self.master_roster:
            for i, student in enumerate(self.master_roster, 1):
                print(f"  {i:2d}. {student}")
        else:
            print("  No students in roster. Add some students first.")
    
    def display_attendance_history(self):
        """Display attendance history"""
        print(f"\n📊 Attendance History ({len(self.attendance_history)} sessions):")
        
        if not self.attendance_history:
            print("  No attendance history available.")
            return
        
        for session_name, session_data in list(self.attendance_history.items())[-5:]:  # Show last 5
            timestamp = datetime.fromisoformat(session_data['timestamp']).strftime('%Y-%m-%d %H:%M')
            stats = session_data['stats']
            print(f"\n  📅 {session_name} ({timestamp})")
            print(f"     Present: {stats['total_present']}/{stats['total_expected']} ({stats['attendance_percentage']}%)")
            print(f"     Status: {stats['status']}")
    
    def display_trends(self):
        """Display attendance trends"""
        days = int(input("\nAnalyze last how many sessions? (default 7): ") or "7")
        trends = self.get_attendance_trends(days)
        
        print(f"\n📈 Attendance Trends (Last {trends.get('sessions_analyzed', 0)} sessions):")
        print(f"   Average Attendance: {trends.get('average_attendance', 0)}%")
        
        if trends.get('frequent_absentees'):
            print("   Frequent Absentees:")
            for student, count in trends['frequent_absentees'].items():
                print(f"     {student}: {count} absences")
    
    def import_from_file(self):
        """Import attendance data from file"""
        filename = input("Enter filename to import from: ").strip()
        try:
            with open(filename, 'r') as f:
                attendee_data = f.read()
            
            session_name = input("Enter session name for this import: ").strip()
            result = self.process_live_attendance(attendee_data, session_name)
            self.display_session_results(result)
            
        except FileNotFoundError:
            print(f"❌ File '{filename}' not found.")
        except Exception as e:
            print(f"❌ Error reading file: {e}")
    
    def export_session(self):
        """Export current session data"""
        if not self.attendance_history:
            print("❌ No session data to export.")
            return
        
        latest_session = list(self.attendance_history.keys())[-1]
        filename = f"attendance_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(filename, 'w') as f:
            json.dump(self.attendance_history[latest_session], f, indent=2)
        
        print(f"✅ Session data exported to: {filename}")
    
    def display_session_results(self, session_data: Dict):
        """Display session results dynamically"""
        print("\n" + "="*60)
        print("📊 ATTENDANCE ANALYSIS RESULTS")
        print("="*60)
        
        stats = session_data['stats']
        print(f"📅 Session: {self.current_session}")
        print(f"🕐 Time: {datetime.fromisoformat(session_data['timestamp']).strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"👥 Present: {stats['total_present']}/{stats['total_expected']} students")
        print(f"📈 Attendance: {stats['attendance_percentage']}%")
        print(f"🏆 Status: {stats['status']}")
        
        if session_data['present']:
            print(f"\n✅ Present Students ({len(session_data['present'])}):")
            for roll in session_data['present']:
                name = session_data['name_mapping'].get(roll, 'Unknown')
                print(f"   {roll}: {name}")
        
        if session_data['absent']:
            print(f"\n❌ Absent Students ({len(session_data['absent'])}):")
            for roll in session_data['absent']:
                print(f"   {roll}")


# ==================== MAIN DYNAMIC EXECUTION ====================
def main():
    """Main function for dynamic roll call system"""
    print("🚀 Starting Dynamic Roll Call Manager...")
    
    # Create dynamic manager
    manager = DynamicRollCallManager()
    
    # Check if this is first run
    if not manager.master_roster:
        print("\n🔧 First time setup detected!")
        setup = input("Would you like to add some students to get started? (y/n): ").lower().strip()
        
        if setup == 'y':
            default_students = input("Enter roll numbers (comma-separated) or press Enter for demo data: ").strip()
            
            if not default_students:
                # Demo data for testing
                default_students = "001,002,012,025,045,099,101"
            
            students = [s.strip().zfill(3) for s in default_students.split(',')]
            manager.add_students_dynamically(students)
    
    # Start interactive mode
    manager.interactive_mode()


if __name__ == "__main__":
    main()