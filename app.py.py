from flask import Flask, render_template, request, redirect, url_for, flash
import pymongo
from bson.objectid import ObjectId

app = Flask(__name__)
app.secret_key = 'super_secret_key'  # Change this in production

# MongoDB connection
client = pymongo.MongoClient('mongodb+srv://jana:jana2008@jana.h9poon3.mongodb.net/')
db = client['student_db']
courses = db['courses']
enrollments = db['enrollments']

# Hardcoded student ID
DEFAULT_STUDENT_ID = "default_student"

# Helper to check time conflict
def has_conflict(student_id, new_course):
    enrolled = list(enrollments.find({'student_id': student_id}))
    for enr in enrolled:
        existing_course = courses.find_one({'_id': enr['course_id']})
        if existing_course['day'] == new_course['day']:
            if (new_course['start_time'] < existing_course['end_time'] and
                existing_course['start_time'] < new_course['end_time']):
                return True
    return False

@app.route('/')
def index():
    return redirect(url_for('student_dashboard'))

# Student routes
@app.route('/student/dashboard')
def student_dashboard():
    return render_template('student_dashboard.html')

@app.route('/student/enroll', methods=['GET', 'POST'])
def student_enroll():
    all_courses = list(courses.find())
    if request.method == 'POST':
        course_id = ObjectId(request.form['course_id'])
        if enrollments.find_one({'student_id': DEFAULT_STUDENT_ID, 'course_id': course_id}):
            flash('Already enrolled')
        else:
            course = courses.find_one({'_id': course_id})
            if has_conflict(DEFAULT_STUDENT_ID, course):
                flash('Time conflict with existing course')
            else:
                enrollments.insert_one({'student_id': DEFAULT_STUDENT_ID, 'course_id': course_id})
                flash('Enrolled successfully')
    return render_template('enroll.html', courses=all_courses)

@app.route('/student/timetable')
def student_timetable():
    enrolled = list(enrollments.find({'student_id': DEFAULT_STUDENT_ID}))
    timetable = []
    for enr in enrolled:
        course = courses.find_one({'_id': enr['course_id']})
        timetable.append(course)
    # Sort by day and start_time
    days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    timetable.sort(key=lambda x: (days_order.index(x['day']), x['start_time']))
    return render_template('timetable.html', timetable=timetable)

# Admin routes
@app.route('/admin/dashboard')
def admin_dashboard():
    all_enrollments = list(enrollments.find())
    enrollment_details = []
    for enr in all_enrollments:
        course = courses.find_one({'_id': enr['course_id']})
        enrollment_details.append({'student': enr['student_id'], 'course': course})
    return render_template('admin_dashboard.html', enrollments=enrollment_details)

@app.route('/admin/courses', methods=['GET', 'POST'])
def admin_courses():
    all_courses = list(courses.find())
    if request.method == 'POST':
        name = request.form['name']
        day = request.form['day']
        start_time = int(request.form['start_time'])
        end_time = int(request.form['end_time'])
        if start_time >= end_time:
            flash('Invalid time')
        else:
            courses.insert_one({'name': name, 'day': day, 'start_time': start_time, 'end_time': end_time})
            flash('Course added')
    return render_template('admin_courses.html', courses=all_courses)

@app.route('/admin/edit_course/<course_id>', methods=['GET', 'POST'])
def admin_edit_course(course_id):
    course = courses.find_one({'_id': ObjectId(course_id)})
    if request.method == 'POST':
        name = request.form['name']
        day = request.form['day']
        start_time = int(request.form['start_time'])
        end_time = int(request.form['end_time'])
        if start_time >= end_time:
            flash('Invalid time')
        else:
            # Check if new schedule conflicts with any enrollment
            updated_course = {'name': name, 'day': day, 'start_time': start_time, 'end_time': end_time}
            conflicting_students = []
            enrs = list(enrollments.find({'course_id': ObjectId(course_id)}))
            for enr in enrs:
                # Temporarily check conflict excluding this course
                other_enrolled = list(enrollments.find({'student_id': enr['student_id'], 'course_id': {'$ne': ObjectId(course_id)}}))
                for other_enr in other_enrolled:
                    other_course = courses.find_one({'_id': other_enr['course_id']})
                    if (updated_course['day'] == other_course['day'] and
                        updated_course['start_time'] < other_course['end_time'] and
                        other_course['start_time'] < updated_course['end_time']):
                        conflicting_students.append(enr['student_id'])
                        break
            if conflicting_students:
                flash(f'Cannot edit: Conflicts for students {", ".join(conflicting_students)}')
            else:
                courses.update_one({'_id': ObjectId(course_id)}, {'$set': updated_course})
                flash('Course updated')
                return redirect(url_for('admin_courses'))
    return render_template('edit_course.html', course=course)

if __name__ == '__main__':
    app.run(debug=True)