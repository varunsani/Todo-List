# TodoApp Backend - Production Ready Personal Todo List API

## Features

### Authentication & Security
- JWT authentication with access & refresh tokens
- Email verification (mandatory)
- Password reset functionality
- bcrypt password hashing
- Token refresh mechanism

### Todo Management
- Multiple todo lists support
- CRUD operations for tasks
- Priority levels (Low, Medium, High, Urgent)
- Status tracking (Pending, In Progress, Completed, Archived, Deleted)
- Due dates and reminders
- Soft delete with restore capability
- File attachments support
- Subtasks support

### Ideas Module
- Quick idea capture
- Convert ideas to todo lists
- Categorization
- Status tracking (New, Considered, Converted, Discarded)

### Notifications
- In-app notifications
- Email reminders for due tasks

## Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL

### Environment Setup

1. Clone and setup:
```bash
cp .env.example .env
# Edit .env with your values