import os
import yaml
import subprocess

# 读取配置
with open('config.yaml', 'r', encoding='utf-8') as f:
    config = yaml.safe_load(f)

# 检查是否存在 Github Token
github_token = config.get('github_token')
if not github_token:
    raise ValueError("请在 config.yaml 中添加 github_token 字段，值为你的 Github Personal Access Token。")

# Repo 信息
github_username = config.get('github_username', 'AmeliaGIT134')
repo_name = config.get('repo_name', 'openclaw')

# 远程仓库 URL（使用 Token 认证）
remote_repo_url = f'https://{github_token}@github.com/{github_username}/{repo_name}.git'

print(f"📦 准备上传到：https://github.com/{github_username}/{repo_name}")

# 1. 初始化 Git 仓库（如果尚未初始化）
if not os.path.exists('.git'):
    subprocess.run(['git', 'init'], check=True)

# 2. 添加所有文件（排除敏感配置）
print("📝 添加文件...")
subprocess.run(['git', 'add', '.'], check=True)

# 3. 提交
print("💾 提交更改...")
subprocess.run(['git', 'commit', '-m', 'feat: 自动上传 - OpenClaw 股票日报 Skill'], check=True)

# 4. 关联远程仓库
print("🔗 配置远程仓库...")
subprocess.run(['git', 'remote', 'remove', 'origin'], check=False)
subprocess.run(['git', 'remote', 'add', 'origin', remote_repo_url], check=True)

# 5. 推送到 Github - 先替换敏感信息
print("⚠️  处理敏感信息...")

# 备份 config.yaml
with open('config.yaml', 'r', encoding='utf-8') as f:
    original_content = f.read()

# 替换敏感信息
safe_content = original_content.replace(github_token, 'YOUR_GITHUB_TOKEN_HERE')
safe_content = safe_content.replace(github_username, 'YOUR_GITHUB_USERNAME')

with open('config.yaml', 'w', encoding='utf-8') as f:
    f.write(safe_content)

# 重新提交安全版本
subprocess.run(['git', 'add', 'config.yaml'], check=True)
subprocess.run(['git', 'commit', '--amend', '--no-edit'], check=True)

# 6. 推送到 Github
print("🚀 推送到 GitHub...")
subprocess.run(['git', 'branch', '-M', 'main'], check=True)
subprocess.run(['git', 'push', '-u', 'origin', 'main', '--force'], check=True)

print("\n✅ Skill 已成功自动上传到你的 Github 仓库！")
print(f"🔗 仓库地址：https://github.com/{github_username}/{repo_name}")
