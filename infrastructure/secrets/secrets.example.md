# Secret Files Setup
# ===================
# Each file should contain ONLY the secret value, no newlines or extra characters
# Use: echo -n "your-secret-value" > secret_file.txt
#
# Required secret files:
#   - db_password.txt        : PostgreSQL database password
#   - redis_password.txt     : Redis password
#   - jwt_secret.txt         : JWT signing secret
#   - metabase_encryption_key.txt : Metabase database encryption key
#
# Generate secrets with:
#   openssl rand -hex 32 > db_password.txt
#   openssl rand -hex 32 > redis_password.txt
#   openssl rand -hex 32 > jwt_secret.txt
#   openssl rand -base64 32 > metabase_encryption_key.txt
#
# IMPORTANT:
#   - Set file permissions to 600 (chmod 600 *.txt)
#   - Never commit these files to version control
#   - Use a secrets manager in production (HashiCorp Vault, AWS Secrets Manager)
