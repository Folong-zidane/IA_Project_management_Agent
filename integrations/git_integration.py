"""
Git Integration for Multi-Agent System
Handles Git operations and version control integration
"""

import os
import subprocess
import json
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
import logging
import tempfile
import shutil

logger = logging.getLogger(__name__)

@dataclass
class GitCommit:
    """Represents a Git commit"""
    hash: str
    author: str
    email: str
    date: datetime
    message: str
    files_changed: List[str]
    insertions: int
    deletions: int

@dataclass
class GitBranch:
    """Represents a Git branch"""
    name: str
    is_current: bool
    last_commit: str
    last_commit_date: datetime

@dataclass
class GitStatus:
    """Represents Git repository status"""
    branch: str
    is_clean: bool
    staged_files: List[str]
    modified_files: List[str]
    untracked_files: List[str]
    ahead: int
    behind: int

class GitIntegration:
    """Handles Git operations and integration"""
    
    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path).resolve()
        self.git_dir = self.repo_path / ".git"
        self._ensure_git_available()
    
    def _ensure_git_available(self):
        """Check if Git is available"""
        try:
            result = subprocess.run(["git", "--version"], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                raise Exception("Git not available")
        except Exception as e:
            logger.error(f"Git not available: {e}")
            raise
    
    def _run_git_command(self, args: List[str], cwd: Optional[Path] = None) -> Tuple[bool, str, str]:
        """Run a Git command and return success, stdout, stderr"""
        try:
            if cwd is None:
                cwd = self.repo_path
            
            result = subprocess.run(
                ["git"] + args,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            return result.returncode == 0, result.stdout.strip(), result.stderr.strip()
        except subprocess.TimeoutExpired:
            return False, "", "Git command timed out"
        except Exception as e:
            return False, "", str(e)
    
    def is_git_repo(self) -> bool:
        """Check if current directory is a Git repository"""
        return self.git_dir.exists() and self.git_dir.is_dir()
    
    def init_repo(self, initial_commit: bool = True) -> bool:
        """Initialize a new Git repository"""
        try:
            if self.is_git_repo():
                logger.info("Repository already initialized")
                return True
            
            success, stdout, stderr = self._run_git_command(["init"])
            if not success:
                logger.error(f"Failed to initialize Git repo: {stderr}")
                return False
            
            # Set up basic configuration
            self._run_git_command(["config", "user.name", "Multi-Agent System"])
            self._run_git_command(["config", "user.email", "system@multiagent.local"])
            
            # Create .gitignore
            gitignore_content = """
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual environments
venv/
env/
ENV/

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Logs
*.log
logs/

# Database
*.db
*.sqlite
*.sqlite3

# Config files with secrets
.env
config/secrets.json

# Temporary files
tmp/
temp/
*.tmp
"""
            
            gitignore_path = self.repo_path / ".gitignore"
            with open(gitignore_path, 'w') as f:
                f.write(gitignore_content.strip())
            
            if initial_commit:
                self.add_files([".gitignore"])
                self.commit("Initial commit with .gitignore")
            
            logger.info("Git repository initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing Git repo: {e}")
            return False
    
    def get_status(self) -> Optional[GitStatus]:
        """Get current Git status"""
        try:
            if not self.is_git_repo():
                return None
            
            # Get current branch
            success, branch, _ = self._run_git_command(["branch", "--show-current"])
            if not success:
                branch = "main"
            
            # Get status
            success, status_output, _ = self._run_git_command(["status", "--porcelain"])
            if not success:
                return None
            
            staged_files = []
            modified_files = []
            untracked_files = []
            
            for line in status_output.split('\n'):
                if not line:
                    continue
                
                status_code = line[:2]
                filename = line[3:]
                
                if status_code[0] in ['A', 'M', 'D', 'R', 'C']:
                    staged_files.append(filename)
                elif status_code[1] in ['M', 'D']:
                    modified_files.append(filename)
                elif status_code == '??':
                    untracked_files.append(filename)
            
            # Get ahead/behind info
            ahead, behind = 0, 0
            success, tracking_output, _ = self._run_git_command(
                ["rev-list", "--left-right", "--count", f"{branch}...origin/{branch}"]
            )
            if success and tracking_output:
                parts = tracking_output.split('\t')
                if len(parts) == 2:
                    ahead, behind = int(parts[0]), int(parts[1])
            
            is_clean = not (staged_files or modified_files or untracked_files)
            
            return GitStatus(
                branch=branch,
                is_clean=is_clean,
                staged_files=staged_files,
                modified_files=modified_files,
                untracked_files=untracked_files,
                ahead=ahead,
                behind=behind
            )
            
        except Exception as e:
            logger.error(f"Error getting Git status: {e}")
            return None
    
    def add_files(self, files: List[str]) -> bool:
        """Add files to Git staging area"""
        try:
            if not files:
                return True
            
            success, stdout, stderr = self._run_git_command(["add"] + files)
            if not success:
                logger.error(f"Failed to add files: {stderr}")
                return False
            
            logger.info(f"Added {len(files)} files to staging area")
            return True
            
        except Exception as e:
            logger.error(f"Error adding files: {e}")
            return False
    
    def commit(self, message: str, files: Optional[List[str]] = None) -> bool:
        """Commit changes to Git"""
        try:
            if files:
                if not self.add_files(files):
                    return False
            
            success, stdout, stderr = self._run_git_command(["commit", "-m", message])
            if not success:
                if "nothing to commit" in stderr:
                    logger.info("Nothing to commit")
                    return True
                logger.error(f"Failed to commit: {stderr}")
                return False
            
            logger.info(f"Committed changes: {message}")
            return True
            
        except Exception as e:
            logger.error(f"Error committing: {e}")
            return False
    
    def create_branch(self, branch_name: str, checkout: bool = True) -> bool:
        """Create a new Git branch"""
        try:
            success, stdout, stderr = self._run_git_command(["branch", branch_name])
            if not success:
                logger.error(f"Failed to create branch: {stderr}")
                return False
            
            if checkout:
                return self.checkout_branch(branch_name)
            
            logger.info(f"Created branch: {branch_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating branch: {e}")
            return False
    
    def checkout_branch(self, branch_name: str) -> bool:
        """Checkout a Git branch"""
        try:
            success, stdout, stderr = self._run_git_command(["checkout", branch_name])
            if not success:
                logger.error(f"Failed to checkout branch: {stderr}")
                return False
            
            logger.info(f"Checked out branch: {branch_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error checking out branch: {e}")
            return False
    
    def get_branches(self) -> List[GitBranch]:
        """Get list of Git branches"""
        try:
            branches = []
            
            success, output, _ = self._run_git_command(["branch", "-v"])
            if not success:
                return branches
            
            for line in output.split('\n'):
                if not line:
                    continue
                
                is_current = line.startswith('*')
                line = line.lstrip('* ')
                parts = line.split()
                
                if len(parts) >= 2:
                    name = parts[0]
                    commit_hash = parts[1]
                    
                    # Get commit date
                    success, date_output, _ = self._run_git_command(
                        ["log", "-1", "--format=%ci", commit_hash]
                    )
                    
                    commit_date = datetime.now()
                    if success and date_output:
                        try:
                            commit_date = datetime.fromisoformat(date_output.replace(' ', 'T', 1))
                        except:
                            pass
                    
                    branches.append(GitBranch(
                        name=name,
                        is_current=is_current,
                        last_commit=commit_hash,
                        last_commit_date=commit_date
                    ))
            
            return branches
            
        except Exception as e:
            logger.error(f"Error getting branches: {e}")
            return []
    
    def get_commit_history(self, limit: int = 10) -> List[GitCommit]:
        """Get Git commit history"""
        try:
            commits = []
            
            success, output, _ = self._run_git_command([
                "log", f"-{limit}", "--pretty=format:%H|%an|%ae|%ci|%s", "--stat"
            ])
            
            if not success:
                return commits
            
            lines = output.split('\n')
            i = 0
            
            while i < len(lines):
                line = lines[i]
                if '|' in line:
                    parts = line.split('|')
                    if len(parts) >= 5:
                        commit_hash = parts[0]
                        author = parts[1]
                        email = parts[2]
                        date_str = parts[3]
                        message = parts[4]
                        
                        # Parse date
                        try:
                            commit_date = datetime.fromisoformat(date_str.replace(' ', 'T', 1))
                        except:
                            commit_date = datetime.now()
                        
                        # Parse file changes
                        files_changed = []
                        insertions = 0
                        deletions = 0
                        
                        i += 1
                        while i < len(lines) and lines[i] and not '|' in lines[i]:
                            stat_line = lines[i].strip()
                            if stat_line and '|' in stat_line:
                                file_part = stat_line.split('|')[0].strip()
                                if file_part:
                                    files_changed.append(file_part)
                            elif 'insertion' in stat_line or 'deletion' in stat_line:
                                # Parse insertions/deletions
                                if 'insertion' in stat_line:
                                    try:
                                        insertions = int(stat_line.split()[0])
                                    except:
                                        pass
                                if 'deletion' in stat_line:
                                    try:
                                        deletions = int(stat_line.split()[0])
                                    except:
                                        pass
                            i += 1
                        
                        commits.append(GitCommit(
                            hash=commit_hash,
                            author=author,
                            email=email,
                            date=commit_date,
                            message=message,
                            files_changed=files_changed,
                            insertions=insertions,
                            deletions=deletions
                        ))
                        continue
                
                i += 1
            
            return commits
            
        except Exception as e:
            logger.error(f"Error getting commit history: {e}")
            return []
    
    def create_tag(self, tag_name: str, message: Optional[str] = None) -> bool:
        """Create a Git tag"""
        try:
            args = ["tag"]
            if message:
                args.extend(["-a", tag_name, "-m", message])
            else:
                args.append(tag_name)
            
            success, stdout, stderr = self._run_git_command(args)
            if not success:
                logger.error(f"Failed to create tag: {stderr}")
                return False
            
            logger.info(f"Created tag: {tag_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating tag: {e}")
            return False
    
    def push_changes(self, remote: str = "origin", branch: Optional[str] = None) -> bool:
        """Push changes to remote repository"""
        try:
            args = ["push", remote]
            if branch:
                args.append(branch)
            
            success, stdout, stderr = self._run_git_command(args)
            if not success:
                logger.error(f"Failed to push: {stderr}")
                return False
            
            logger.info("Pushed changes to remote")
            return True
            
        except Exception as e:
            logger.error(f"Error pushing changes: {e}")
            return False
    
    def pull_changes(self, remote: str = "origin", branch: Optional[str] = None) -> bool:
        """Pull changes from remote repository"""
        try:
            args = ["pull", remote]
            if branch:
                args.append(branch)
            
            success, stdout, stderr = self._run_git_command(args)
            if not success:
                logger.error(f"Failed to pull: {stderr}")
                return False
            
            logger.info("Pulled changes from remote")
            return True
            
        except Exception as e:
            logger.error(f"Error pulling changes: {e}")
            return False
    
    def add_remote(self, name: str, url: str) -> bool:
        """Add a remote repository"""
        try:
            success, stdout, stderr = self._run_git_command(["remote", "add", name, url])
            if not success:
                logger.error(f"Failed to add remote: {stderr}")
                return False
            
            logger.info(f"Added remote: {name} -> {url}")
            return True
            
        except Exception as e:
            logger.error(f"Error adding remote: {e}")
            return False
    
    def get_diff(self, file_path: Optional[str] = None, staged: bool = False) -> str:
        """Get Git diff"""
        try:
            args = ["diff"]
            if staged:
                args.append("--staged")
            if file_path:
                args.append(file_path)
            
            success, output, _ = self._run_git_command(args)
            if success:
                return output
            return ""
            
        except Exception as e:
            logger.error(f"Error getting diff: {e}")
            return ""
    
    def stash_changes(self, message: Optional[str] = None) -> bool:
        """Stash current changes"""
        try:
            args = ["stash"]
            if message:
                args.extend(["push", "-m", message])
            
            success, stdout, stderr = self._run_git_command(args)
            if not success:
                logger.error(f"Failed to stash: {stderr}")
                return False
            
            logger.info("Stashed changes")
            return True
            
        except Exception as e:
            logger.error(f"Error stashing changes: {e}")
            return False
    
    def apply_stash(self, stash_index: int = 0) -> bool:
        """Apply stashed changes"""
        try:
            success, stdout, stderr = self._run_git_command(["stash", "apply", f"stash@{{{stash_index}}}"])
            if not success:
                logger.error(f"Failed to apply stash: {stderr}")
                return False
            
            logger.info(f"Applied stash {stash_index}")
            return True
            
        except Exception as e:
            logger.error(f"Error applying stash: {e}")
            return False
    
    def auto_commit_project_changes(self, project_name: str, changes_summary: str) -> bool:
        """Automatically commit project changes with descriptive message"""
        try:
            status = self.get_status()
            if not status or status.is_clean:
                logger.info("No changes to commit")
                return True
            
            # Add all modified and new files
            all_files = status.modified_files + status.untracked_files
            if not self.add_files(all_files):
                return False
            
            # Create descriptive commit message
            commit_message = f"[{project_name}] {changes_summary}\n\n"
            
            if status.modified_files:
                commit_message += f"Modified files: {', '.join(status.modified_files[:5])}"
                if len(status.modified_files) > 5:
                    commit_message += f" and {len(status.modified_files) - 5} more"
                commit_message += "\n"
            
            if status.untracked_files:
                commit_message += f"New files: {', '.join(status.untracked_files[:5])}"
                if len(status.untracked_files) > 5:
                    commit_message += f" and {len(status.untracked_files) - 5} more"
                commit_message += "\n"
            
            commit_message += f"\nAuto-committed by Multi-Agent System at {datetime.now().isoformat()}"
            
            return self.commit(commit_message)
            
        except Exception as e:
            logger.error(f"Error auto-committing changes: {e}")
            return False
    
    def create_feature_branch(self, feature_name: str, base_branch: str = "main") -> bool:
        """Create a feature branch for development"""
        try:
            # Ensure we're on the base branch
            if not self.checkout_branch(base_branch):
                return False
            
            # Pull latest changes
            self.pull_changes()
            
            # Create and checkout feature branch
            branch_name = f"feature/{feature_name}"
            return self.create_branch(branch_name, checkout=True)
            
        except Exception as e:
            logger.error(f"Error creating feature branch: {e}")
            return False
    
   # Fichier : integrations/git_integration.py

    def get_repository_info(self) -> Dict[str, Any]:
        """Get comprehensive repository information"""
        try:
            info = {
                "is_repo": self.is_git_repo(),
                "status": None,
                "branches": [],
                "recent_commits": [],
                "remotes": [],
                "tags": []
            }
            
            if not info["is_repo"]:
                return info
            
            # CORRECTION : Appeler get_status() une seule fois et vérifier le résultat.
            # Cela corrige l'erreur de Pylance et rend le code plus efficace.
            status = self.get_status()
            if status:
                info["status"] = asdict(status)
            
            # Get branches
            info["branches"] = [asdict(branch) for branch in self.get_branches()]
            
            # Get recent commits
            info["recent_commits"] = [asdict(commit) for commit in self.get_commit_history(5)]
            
            # Get remotes
            success, remotes_output, _ = self._run_git_command(["remote", "-v"])
            if success:
                info["remotes"] = remotes_output.split('\n') if remotes_output else []
            
            # Get tags
            success, tags_output, _ = self._run_git_command(["tag", "-l"])
            if success:
                info["tags"] = tags_output.split('\n') if tags_output else []
            
            return info
            
        except Exception as e:
            logger.error(f"Error getting repository info: {e}")
            return {"is_repo": False, "error": str(e)}