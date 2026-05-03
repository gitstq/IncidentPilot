# Contributing to IncidentPilot 🚨

Thank you for your interest in contributing to IncidentPilot! This document provides guidelines for contributing.

## 📋 Getting Started

### Prerequisites
- Python 3.8 or higher
- Git
- A GitHub account

### Development Setup

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/your-username/IncidentPilot.git
   cd IncidentPilot
   ```
3. Install in development mode:
   ```bash
   pip install -e .
   ```
4. Run tests:
   ```bash
   python tests/test_incidentpilot.py
   ```

## 🔧 Development Guidelines

### Code Style
- Follow PEP 8 conventions
- Use type hints for all function signatures
- Add docstrings to all public classes and methods
- Keep functions focused and under 50 lines when possible

### Commit Messages
Follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

```
feat: add new collector for Datadog metrics
fix: resolve category classification for network alerts
docs: update README installation instructions
refactor: simplify LLM response parsing logic
test: add unit tests for workflow engine
```

### Pull Request Process
1. Create a feature branch from `main`
2. Make your changes with clear commit messages
3. Ensure all tests pass
4. Submit a PR with a clear description of the changes

## 🐛 Reporting Issues

When reporting bugs, please include:
- Python version
- Operating system
- Steps to reproduce
- Expected vs actual behavior
- Error logs (if any)

## 📜 License

By contributing, you agree that your contributions will be licensed under the MIT License.
