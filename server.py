import sqlite3
from datetime import datetime, timedelta
from mcp.server.fastmcp import FastMCP
import os

# Initialize Server
mcp = FastMCP("LeetCode-SRS-Manager")
DB_FILE = os.environ.get("DB_FILE")

def get_db():
    """Connect to database. Run migrations separately using migrate.py"""
    conn = sqlite3.connect(DB_FILE)
    return conn

@mcp.tool()
def add_new_problem(project: str, title: str, url: str, rating: str = "GOOD"):
    """
    Add a newly completed problem to the database and set review interval based on difficulty rating.
    Args:
        project: Project name (e.g. "LeetCode", "HackerRank")
        title: Problem title (e.g. "Two Sum")
        url: Problem URL (e.g. "https://leetcode.com/problems/two-sum/")
        rating: Initial completion difficulty rating (default GOOD), must be one of:
                'AGAIN' (Very hard/failed - review tomorrow)
                'HARD' (Took a long time - review in 1 day)
                'GOOD' (Normal - review in 2 days)
                'EASY' (Very easy - review in 4 days)
    """
    rating = rating.upper()
    # Initial intervals based on difficulty rating
    initial_intervals = {'AGAIN': 1, 'HARD': 1, 'GOOD': 2, 'EASY': 4}
    
    if rating not in initial_intervals:
        return "Invalid rating. Please use: AGAIN, HARD, GOOD, or EASY"
    
    conn = get_db()
    c = conn.cursor()
    interval = initial_intervals[rating]
    next_review = (datetime.now() + timedelta(days=interval)).strftime('%Y-%m-%d')
    completed_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    try:
        c.execute("INSERT INTO problems VALUES (?, ?, ?, ?, ?, ?)", (project, title, url, next_review, interval, completed_at))
        conn.commit()
        return f"✅ Added: [{project}] {title}\n   📊 Difficulty: {rating}\n   📅 First review: {next_review} (in {interval} day{'s' if interval > 1 else ''})"
    except sqlite3.IntegrityError:
        return f"⚠️  Problem already exists: [{project}] {title}\n💡 Use submit_review to update progress."
    finally:
        conn.close()

@mcp.tool()
def list_all_problems(project: str = None):
    """
    List all completed problems with their completion time and review status.
    Args:
        project: Optional project name filter (e.g. "LeetCode"), shows all projects if not provided
    """
    conn = get_db()
    c = conn.cursor()
    
    if project:
        c.execute("SELECT project, title, url, completed_at, next_review, interval FROM problems WHERE project = ? ORDER BY completed_at DESC", (project,))
    else:
        c.execute("SELECT project, title, url, completed_at, next_review, interval FROM problems ORDER BY completed_at DESC")
    
    rows = c.fetchall()
    conn.close()
    
    if not rows:
        if project:
            return f"📭 No problems found in [{project}]\n💡 Use add_new_problem to add some!"
        return "📭 No problems yet\n💡 Use add_new_problem to add your first problem!"
    
    result = f"📚 All Problems {'(' + project + ')' if project else ''}\n"
    result += "=" * 60 + "\n\n"
    
    for i, r in enumerate(rows, 1):
        proj, title, url, completed_at, next_review, interval = r
        result += f"{i}. [{proj}] {title}\n"
        result += f"   🔗 {url}\n"
        result += f"   ✅ Completed: {completed_at}\n"
        result += f"   📅 Next review: {next_review} (every {interval} day{'s' if interval > 1 else ''})\n\n"
    
    return result

@mcp.tool()
def get_todays_reviews():
    """
    Query all problems that need to be reviewed (today and overdue).
    """
    conn = get_db()
    c = conn.cursor()
    today = datetime.now().strftime('%Y-%m-%d')
    
    # Find all problems where "next review date" <= today (includes overdue)
    c.execute("SELECT project, title, url, interval, next_review FROM problems WHERE next_review <= ? ORDER BY next_review", (today,))
    rows = c.fetchall()
    conn.close()
    
    if not rows:
        return "🎉 Great! No problems to review.\n💡 Want to add_new_problem?"
    
    result = "📅 Review Queue (Due & Overdue)\n"
    result += "=" * 60 + "\n\n"
    
    for i, r in enumerate(rows, 1):
        proj, title, url, interval, next_review = r
        # Calculate days overdue
        days_diff = (datetime.now() - datetime.strptime(next_review, '%Y-%m-%d')).days
        overdue_text = f" ⚠️ {days_diff} day{'s' if days_diff > 1 else ''} overdue" if days_diff > 0 else " 🆕 Due today"
        
        result += f"{i}. [{proj}] {title}{overdue_text}\n"
        result += f"   🔗 {url}\n"
        result += f"   🔄 Current interval: {interval} day{'s' if interval > 1 else ''}\n"
        result += f"   📅 Was due: {next_review}\n\n"
    
    return result

@mcp.tool()
def submit_review(project: str, title: str, rating: str):
    """
    Submit review result and update next review time.
    Args:
        project: Project name
        title: Problem title
        rating: Self-assessed difficulty, must be one of:
                'AGAIN' (Forgot/failed - review tomorrow)
                'HARD' (Took long time - interval x1.2)
                'GOOD' (Normal - interval x2.5)
                'EASY' (Very easy - interval x4.0)
    """
    rating = rating.upper()
    valid_ratings = {'AGAIN': 0, 'HARD': 1.2, 'GOOD': 2.5, 'EASY': 4.0}
    
    if rating not in valid_ratings:
        return "Invalid rating. Please use: AGAIN, HARD, GOOD, or EASY"

    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT interval FROM problems WHERE project=? AND title=?", (project, title))
    row = c.fetchone()
    
    if not row:
        conn.close()
        return f"Problem [{project}] {title} not found. Please use add_new_problem to add it first."
    
    current_interval = row[0]
    multiplier = valid_ratings[rating]
    
    # Calculate new interval
    if rating == 'AGAIN':
        new_interval = 1
    else:
        new_interval = int(current_interval * multiplier)
        if new_interval < 1: new_interval = 1 # At least 1 day
        
    # Calculate new date
    new_date = (datetime.now() + timedelta(days=new_interval)).strftime('%Y-%m-%d')
    
    c.execute("UPDATE problems SET next_review = ?, interval = ? WHERE project = ? AND title = ?", (new_date, new_interval, project, title))
    conn.commit()
    conn.close()
    
    # Format response with emoji based on rating
    rating_emoji = {'AGAIN': '😓', 'HARD': '😅', 'GOOD': '😊', 'EASY': '🎉'}
    emoji = rating_emoji.get(rating, '✅')
    
    return f"{emoji} Review submitted: [{project}] {title}\n   📊 Rating: {rating}\n   📅 Next review: {new_date} (in {new_interval} day{'s' if new_interval > 1 else ''})"

@mcp.tool()
def modify_review_schedule(project: str, title: str, interval_days: int = None, next_review_date: str = None):
    """
    Manually modify the review interval and/or next review date for a problem.
    At least one of interval_days or next_review_date must be provided.
    Args:
        project: Project name
        title: Problem title
        interval_days: New interval in days (optional)
        next_review_date: New next review date in YYYY-MM-DD format (optional)
    """
    if interval_days is None and next_review_date is None:
        return "❌ Error: Must provide at least one of interval_days or next_review_date"
    
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT interval, next_review FROM problems WHERE project=? AND title=?", (project, title))
    row = c.fetchone()
    
    if not row:
        conn.close()
        return f"❌ Problem [{project}] {title} not found. Use add_new_problem to add it first."
    
    current_interval, current_next_review = row
    
    # Use provided values or keep current ones
    new_interval = interval_days if interval_days is not None else current_interval
    new_next_review = next_review_date if next_review_date is not None else current_next_review
    
    # Validate date format if provided
    if next_review_date:
        try:
            datetime.strptime(next_review_date, '%Y-%m-%d')
        except ValueError:
            conn.close()
            return "❌ Invalid date format. Use YYYY-MM-DD (e.g., 2026-01-30)"
    
    # Validate interval
    if new_interval < 1:
        conn.close()
        return "❌ Interval must be at least 1 day"
    
    c.execute("UPDATE problems SET next_review = ?, interval = ? WHERE project = ? AND title = ?", 
              (new_next_review, new_interval, project, title))
    conn.commit()
    conn.close()
    
    changes = []
    if interval_days is not None:
        changes.append(f"interval: {current_interval} → {new_interval} days")
    if next_review_date is not None:
        changes.append(f"next review: {current_next_review} → {new_next_review}")
    
    return f"✅ Updated [{project}] {title}\n   📝 Changed: {', '.join(changes)}"


if __name__ == "__main__":
    mcp.run()
