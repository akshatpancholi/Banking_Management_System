import hashlib
import random
import string
import logging
from datetime import datetime, timedelta
from database import connect_to_database

logger = logging.getLogger("banking_system.core")

# ENCRYPT AND verify pin

def hash_pin(pin):
    return hashlib.sha256(pin.encode()).hexdigest()

def verify_pin(input_pin, stored_hash):
    return hash_pin(input_pin) == stored_hash


# DB AND TABLE INITIALIZATION

def initialize_tables():
    connection = connect_to_database()

    if not connection:
        return False

    try:
        cursor = connection.cursor()

        create_accounts_table = """
        CREATE TABLE IF NOT EXISTS accounts (
            account_number VARCHAR(50) PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            pin VARCHAR(64) NOT NULL,
            balance DECIMAL(15,2) DEFAULT 0.00,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """

        create_audit_table = """
        CREATE TABLE IF NOT EXISTS audit (
        id SERIAL PRIMARY KEY,
        account_number VARCHAR(50),
        holder_name VARCHAR(100),
        action VARCHAR(100) NOT NULL,
        amount DECIMAL(15,2) DEFAULT 0.00,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (account_number) REFERENCES accounts(account_number)
        ON DELETE CASCADE
        );
    """
        
        cursor.execute(create_accounts_table)
        cursor.execute(create_audit_table)

        connection.commit()
        cursor.close()
        return True

    except Exception as error:
        logger.error(f"Error creating tables: {error}")

    finally:
        cursor.close()
        connection.close()

#ACCOUNT CLASS
class Account:
    def __init__(self, name = "", pin = "", account_number = ""):
        self.__account_number = (
            account_number if account_number else self.__generate_account_number()
        )

        self.__name = name
        self.__pin = hash_pin(pin) if pin else""
        self.__balance = 0.0
        

    @staticmethod

    def __generate_account_number():
        return "".join(random.choices(string.ascii_uppercase + string.digits, k = 10))
    

    # GETTERS

    def get_account_number(self):
        return self.__account_number
    
    def get_name(self):
        return self.__name
    
    def get_pin_hash(self):
        return self.__pin
    
    def get_balance(self):
        return self.__balance
    
    #SETTERS

    def set_name(self,name):
        self.__name = name

    def set_pin_hash(self,pin):
        self.__pin = hash_pin(pin)

    def set_balance(self,balance):
        self.__balance = balance

    
    # UTILITY METHODS

    def deposit(self, amount):
        amount = round(float(amount), 2)
        if amount <= 0:
            print("Deposit amount must be positive.")
            return False
        
        self.__balance = round(self.__balance + amount, 2)
        return True

    def withdraw(self, amount):
        amount = round(float(amount), 2)
        if amount <= 0 or amount > self.__balance:
            print("Withdrawal amount must be positive and not exceed the balance.")
            return False
        
        self.__balance = round(self.__balance - amount, 2)
        return True
    

    #DATABASE CRUD 

    @classmethod

    def load_from_db(cls,account_number,pin):
        connection = connect_to_database()
        if not connection:
            return False
        
        try:
            cursor = connection.cursor()
            cursor.execute("SELECT account_number, name, pin, balance FROM accounts WHERE account_number = %s", 
                (account_number,),
            )

            result = cursor.fetchone()
            connection.commit()
            cursor.close()
            if result:
                stored_pin_hash = result[2]
                if verify_pin(pin, stored_pin_hash):
                    account = cls(result[1],pin, result[0])
                    account.set_balance(float(result[3]))
                    return account

        except Exception as error:
            logger.error(f"Error loading account from database: {error}")
            return None
        


    
    def save_to_db(self):
        connection = connect_to_database()
        if not connection:
            return False
        try:
            cursor = connection.cursor()
            cursor.execute(
                """INSERT INTO accounts (account_number, name, pin, balance)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (account_number)
                DO UPDATE SET name = %s, pin = %s, balance = %s""",
                   (
                       self.__account_number,
                       self.__name, 
                       self.__pin,
                       self.__balance,
                       self.__name,
                       self.__pin,
                       self.__balance
                   )
                
            )
            connection.commit()
            cursor.close()
            return True
        
        except Exception as error:
            logger.error(f"Error creating/updating account to database: {error}")
            return False

    def delete_from_db(self):
        connection = connect_to_database()
        if not connection:
            return False
        try:
            cursor = connection.cursor()
            cursor.execute("DELETE FROM audit WHERE account_number = %s",
                           (self.__account_number,),
            )
            cursor.execute(
                "DELETE FROM accounts WHERE account_number = %s",
            (self.__account_number,),
            )
            connection.commit()
            cursor.close()
            return True
        except Exception as error:
            logger.error(f"Error closing account,{error}")
            return None

#AUDIT CLASS

class Audit:
    @staticmethod
    def log_action(account_number,holder_name,action,amount = 0.0):
        connection = connect_to_database()
        if not connection:
            return False
        try:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO audit (account_number,holder_name,action,amount) VALUES (%s,%s,%s,%s)",
                (account_number,
                 holder_name,
                 action,
                 amount
                ),
            )

            connection.commit()
            cursor.close()
            return True
        
        except Exception as error:
            logger.error("Error auditing action: %s", error)
            return None

    @staticmethod
    def count_recent_actions(account_number, action, minutes=15):
        """Count how many times `action` was logged for this account in the last `minutes`."""
        connection = connect_to_database()
        if not connection:
            return 0
        try:
            cursor = connection.cursor()
            cutoff = datetime.now() - timedelta(minutes=minutes)
            cursor.execute(
                """
                SELECT COUNT(*) FROM audit
                WHERE account_number = %s AND action = %s AND timestamp >= %s
                """,
                (account_number, action, cutoff),
            )
            count = cursor.fetchone()[0]
            cursor.close()
            return count
        except Exception as error:
            logger.error("Error counting recent actions: %s", error)
            return 0
        finally:
            connection.close()

    @staticmethod
    def get_single_audit_logs(account_number):
        connection = connect_to_database()
        if not connection:
            return []
        try:
            cursor = connection.cursor()
            cursor.execute(
                """
                    SELECT id,holder_name,action,amount,timestamp
                    FROM audit 
                    WHERE account_number = %s 
                    ORDER BY timestamp DESC
                """,
                (account_number,),
            )
            results = cursor.fetchall()
            connection.commit()
            cursor.close()
            logs = []
            for row in results:
                logs.append({
                    "id": row[0],
                    "holder_name": row[1],
                    "action": row[2],
                    "amount": float(row[3]),
                    "timestamp": row[4].strftime("%Y-%m-%d %H:%M:%S")
                })
            return logs
        
        except Exception as error:
            logger.error(f"Error logging {account_number}actions, {error}")
            return None
            
    @staticmethod
    def get_all_audit_logs():
        connection = connect_to_database()
        if not connection:
            return []
        try:
            cursor = connection.cursor()
            cursor.execute(
                """
                    SELECT id,holder_name,action,amount,timestamp
                    FROM audit 
                    ORDER BY timestamp DESC
                """,
            )
            results = cursor.fetchall()
            connection.commit()
            cursor.close()
            logs = []
            for row in results:
                logs.append({
                   "id": row[0],
                   "holder_name": row[1],   
                    "action": row[2],
                    "amount": float(row[3]),
                    "timestamp": row[4],
                })
            return logs
        
        except Exception as error:
            logger.error(f"Error logging all  audit actions, {error}")
            return None
    
    @staticmethod
    def clear_single_audit_logs(account_number):
        connection = connect_to_database()
        if not connection:
            return False
        try:
            cursor = connection.cursor()
            cursor.execute(
                "DELETE FROM audit WHERE account_number = %s",
                (account_number,),
            )
            connection.commit()
            cursor.close()
            return True
        except Exception as error:
            logger.error(f"Error clearing  {account_number}, {error}")
            return False
        
    @staticmethod
    def clear_all_audit_logs():
        connection = connect_to_database()
        if not connection:
            return False
        try:
            cursor = connection.cursor()
            cursor.execute(
                "DELETE FROM audit",)
            connection.commit()
            cursor.close()  
            return True
        except Exception as error:
            logger.error(f"Error clearing all audit logs, {error}")
            return False
    

#BANKING SYSTEM CLASS

class BankSystem:
    def __init__(self):
        initialize_tables()

    def create_account(self, name, pin):
        account = Account(name, pin)
        if account.save_to_db():
            Audit.log_action(account.get_account_number(), account.get_name(), "Account Created",0.0)
            return account
        return None
        
    def read_account(self, account_number, pin):
        account = Account.load_from_db(account_number, pin)
        if account:
            Audit.log_action(account_number, account.get_name(), "Details Checked",0.0)
            return account
        return None

    # ---- SECURE LOGIN WITH BRUTE-FORCE LOCKOUT ----

    MAX_LOGIN_ATTEMPTS = 5
    LOCKOUT_WINDOW_MINUTES = 15

    def login(self, account_number, pin):
        """
        Attempt a login with brute-force protection.
        Returns (account_or_None, message).
        """
        holder_name = self.get_account_holder_name(account_number)
        if not holder_name:
            return None, "Invalid account number or PIN."

        recent_failures = Audit.count_recent_actions(
            account_number, "Failed Login Attempt", self.LOCKOUT_WINDOW_MINUTES
        )
        if recent_failures >= self.MAX_LOGIN_ATTEMPTS:
            return None, (
                f"Account temporarily locked after {self.MAX_LOGIN_ATTEMPTS} failed attempts. "
                f"Try again in {self.LOCKOUT_WINDOW_MINUTES} minutes."
            )

        account = Account.load_from_db(account_number, pin)
        if account:
            Audit.log_action(account_number, account.get_name(), "Login Successful", 0.0)
            return account, "success"

        Audit.log_action(account_number, holder_name, "Failed Login Attempt", 0.0)
        remaining = self.MAX_LOGIN_ATTEMPTS - (recent_failures + 1)
        if remaining > 0:
            return None, f"Invalid account number or PIN. {remaining} attempt(s) remaining before lockout."
        return None, f"Invalid PIN. Account is now locked for {self.LOCKOUT_WINDOW_MINUTES} minutes."
    
    def update_account(self,account):
        return account.save_to_db()
    
    def delete_account(self, account_number, pin):
        account = Account.load_from_db(account_number, pin)
        if account:
            success = account.delete_from_db()
        if success:
            Audit.log_action(account_number, account.get_name(), "Account Closed",0.0)
            return True
        return False
    
    def deposit(self, account_number, pin, amount):
        account = Account.load_from_db(account_number, pin)
        if account and account.deposit(amount):
            account.save_to_db()
            Audit.log_action(account_number, account.get_name(), "Amount Deposited", amount)
            return True
        return False
    
    def withdraw(self, account_number, pin, amount):
        account = Account.load_from_db(account_number, pin)
        if account and account.withdraw(amount):
            account.save_to_db()
            Audit.log_action(account_number, account.get_name(), "Amount Withdrawn", amount)
            return True
        return False
    
    def get_account_balance(self, account_number, pin):
        account = Account.load_from_db(account_number, pin)
        if account:
            Audit.log_action(account_number, account.get_name(), "Balance Checked",0.0)
            return account.get_balance()
        return None
    
    def get_single_audit_logs(self, account_number):
        return Audit.get_single_audit_logs(account_number)
    
    def get_all_audit_logs(self):
        return Audit.get_all_audit_logs()
    
    def clear_single_audit_logs(self, account_number):
        return Audit.clear_single_audit_logs(account_number)
    
    def clear_all_audit_logs(self):
        return Audit.clear_all_audit_logs()

    # ---- ACCOUNT NAME LOOKUP (no PIN required, used for transfers) ----

    def get_account_holder_name(self, account_number):
        connection = connect_to_database()
        if not connection:
            return None
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT name FROM accounts WHERE account_number = %s",
                (account_number,),
            )
            result = cursor.fetchone()
            cursor.close()
            return result[0] if result else None
        except Exception as error:
            logger.error(f"Error fetching account holder name: {error}")
            return None
        finally:
            connection.close()

    # ---- FUND TRANSFER BETWEEN ACCOUNTS ----

    def transfer(self, from_account_number, from_pin, to_account_number, amount):
        if from_account_number == to_account_number:
            print("Cannot transfer to the same account.")
            return False, "Cannot transfer to the same account."

        if amount <= 0:
            return False, "Transfer amount must be positive."

        sender = Account.load_from_db(from_account_number, from_pin)
        if not sender:
            return False, "Invalid sender account or PIN."

        recipient_name = self.get_account_holder_name(to_account_number)
        if not recipient_name:
            return False, "Recipient account does not exist."

        if not sender.withdraw(amount):
            return False, "Insufficient balance."

        sender.save_to_db()
        Audit.log_action(from_account_number, sender.get_name(), "Transfer Sent", amount)

        # Credit recipient directly (no PIN needed for a deposit-only credit)
        connection = connect_to_database()
        if not connection:
            # rollback sender's balance since recipient couldn't be credited
            sender.deposit(amount)
            sender.save_to_db()
            return False, "Database error while crediting recipient."
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE accounts SET balance = balance + %s WHERE account_number = %s",
                (amount, to_account_number),
            )
            connection.commit()
            cursor.close()
        except Exception as error:
            logger.error(f"Error crediting recipient: {error}")
            sender.deposit(amount)
            sender.save_to_db()
            return False, "Database error while crediting recipient."
        finally:
            connection.close()

        Audit.log_action(to_account_number, recipient_name, "Transfer Received", amount)
        return True, f"₹{amount:.2f} transferred to {recipient_name} ({to_account_number})."

    # ---- ADMIN: PORTFOLIO OF ALL ACCOUNTS ----

    def get_all_accounts_summary(self):
        connection = connect_to_database()
        if not connection:
            return []
        try:
            cursor = connection.cursor()
            cursor.execute(
                """
                SELECT account_number, name, balance, created_at
                FROM accounts
                ORDER BY created_at DESC
                """
            )
            rows = cursor.fetchall()
            cursor.close()
            return [
                {
                    "account_number": row[0],
                    "name": row[1],
                    "balance": float(row[2]),
                    "created_at": row[3],
                }
                for row in rows
            ]
        except Exception as error:
            logger.error(f"Error fetching account summary: {error}")
            return []
        finally:
            connection.close()
    

# VALID AMOUNT INPUT

def get_valid_amount(prompt):
    while True:
        try:
            amount = float(input(prompt))
            if amount <= 0:
                print("Amount must be greater than zero. Please try again.")
                continue
            
            return amount
        except ValueError:
            print("Please enter a valid amount in numbers")


# CLI FUNCTIONS

# CREATE ACCOUNT CLI

def create_account_cli(bank):
    print("=" * 40)
    print("CREATE NEW ACCOUNT")
    print("="*40)

    name = input("Enter your name : ").strip()
    if not name:
        print("Name can not be empty/ignored")
        input("Press Enter to continue...")
        return
    
    pin = input("Enter your 4-digit PIN: ").strip()

    if len(pin) != 4 or not pin.isdigit():
        print("PIN must be a 4-digit number.")
        input("Press Enter to continue...")
        return

    confirm_pin = input("Confirm your PIN: ").strip()

    if pin != confirm_pin:
        print("PIN is not matching")
        input("Press Enter to continue...")
        return
    
    account = bank.create_account(name,pin)
    if account:
        print(f"\nAccount successfully created!")
        print(f"Account Number : {account.get_account_number()}.")
        print(f"Save your Account NUMBER and PIN securely.")
    else:
        print(f"\n Account can not be created,try again")
    input("Press enter to continue..")
   
# LOGGED IN FUNCTION
def check_balance_cli(bank,account,pin) :
    print("=" * 40)
    print("CURRENT ACCOUNT BALANCE")
    print("="*40)

    balance = bank.get_account_balance(account.get_account_number(),pin)
    if balance is not None:
        print(f"Current Balance : ₹{balance : .2f}")
    else:
        print("Error Checking Balance , try again")
    input("Press enter to continue")



def deposit_money_cli(bank,account,pin):
    print("=" * 40)
    print("DEPOSIT MONEY")
    print("="*40)

    amount = get_valid_amount("Enter deposit amount :₹ ")

    if bank.deposit(account.get_account_number(),pin,amount):
        print(f"₹ {amount:.2f} successfully deposited")
        balance = bank.get_account_balance(account.get_account_number(),pin)
        if balance is not None:
          print(f"New Balance : ₹{balance : 2f}")
    else:
        print("Error depositing Balance , try again")
    input("Press enter to continue")
    



def withdraw_money_cli(bank,account,pin):
    print("=" * 40)
    print("WITHDRAW MONEY")
    print("="*40)

    amount = get_valid_amount("Enter withdraw amount :₹ ")

    if bank.withdraw(account.get_account_number(),pin,amount):
        print(f"₹ {amount:.2f} successfully withdrawn")
        balance = bank.get_account_balance(account.get_account_number(),pin)
        if balance is not None:
          print(f"New Balance : ₹{balance : 2f}")
    else:
        print("Error withdrawing Balance , try again")
    input("Press enter to continue")

def transaction_history_cli(bank,account,pin):
    print("=" * 40)
    print("USER TRANSACTION HISTORY")
    print("="*40)

    logs = bank.get_single_audit_logs(account.get_account_number())

    if not logs:
        print("No transaction found")
    else:
        for log in logs:
            print(
                f"{log['timestamp']} {log['action']} - ₹{log['amount']:.2f} By: {log['holder_name']}"
                )

   
    

def update_account_info_cli(bank,account,pin):
    print("=" * 40)
    print("UPDATE ACCOUNT INFO")
    print("="*40)

    new_name = input("Enter your name : ").strip()
    if new_name:
        account.set_name(new_name)
        if bank.update_account(account):
          Audit.log_action(
              account.get_account_number(),
              account.get_name(),
              "Account info updated",
              0.0
            )
          print("Name updated successfully")
        else:
            print("Error updating account")
    
    else:
        print("No changes made.")
    input("Press enter to continue..")
        

       


    
    
 

  



def change_pin_logout_cli(bank,account,pin):
    print("=" * 40)
    print("CHANGE ACCOUNT PIN")
    print("="*40)

    old_pin = input("Enter current PIN: ").strip()
    if old_pin != pin:
        print("Incorrect current pin.")
        input("press enter to continue")
        return False

    new_pin = input("Enter 4-digit new PIN :").strip()
    if len(pin) != 4 or not new_pin.isdigit():
        print("PIN must be a 4-digit number.")
        input("Press Enter to continue...")
        return

    confirm_pin = input("Confirm your PIN: ").strip()

    if new_pin != confirm_pin:
        print("PIN is not matching")
        input("Press Enter to continue...")
        return False
    
    account.set_pin_hash(new_pin)
    if bank.update_account(account):
          Audit.log_action(
              account.get_account_number(),
              account.get_name(),
              "PIN Changed (Auto Logout)",
              0.0
            )
          print("Pin updated successfully. You will be logout")
          print("Press Enter to continue")
          return True
    
    print("Error updating PIN,try again")
    input("Press enter to continue..")
    return False

    


def delete_account_cli(bank,account,pin):
    print("=" * 40)
    print("CLOSE ACCOUNT")
    print("="*40)


    confirm  = input("Are you sure you want to delete this account ? (yes/no) : ".strip().lower())

    if confirm != "yes":
        print("Account deletion cancelled.")
        input("Press enter to continue..")
        return False

    re_pin = input("re-Enter you PIN to confirm:").strip()
    if re_pin != pin:
        print("PIN did not match . Account not closed")
        input("Press Enter to continue...")
        return False
    
    if bank.delete_account(account.get_account_number(),pin):
        print("Account closed successfully")
        input("Press enter to continue..")
        return True

    
    print("Error closing account,try again")
    input("Press enter to continue..")
    return False




# LOGIN ACCOUNT CLI FUNCTION

def login_account_cli(bank):
    print("=" * 40)
    print("Login Account")
    print("="*40)

    account_number = input("Enter your Account Number : ").strip()
    if not account_number:
        print("Account can not be empty/ignored.")
        input("Press enter to continue")
        return
    
    pin = input("Enter 4-digit PIN : ").strip()
    account, message = bank.login(account_number, pin)
    if not account:
        print(message)
        input("Press Enter to continue")
        return
    
   
    

    
    while True:
        print("=" * 40)
        print(f"WELCOME, {account.get_name()}!")
        print(f"ACCOUNT NUMBER : {account.get_account_number()}!")
        print("=" * 40)
        print("1. Check Balance")
        print("2. Deposite Balance")
        print("3. Withdraw Balance")
        print("4. Transaction History ")
        print("5. Update Account Info")
        print("6. Update Account Pin ")
        print("7. Close Account")
        print("8. Logout")
        print("=" * 40)

        choice = input("Enter your choice (1-8) : ").strip()

        if choice == "1":
            check_balance_cli(bank,account,pin)
        
        elif choice == "2":
            deposit_money_cli(bank,account,pin)
        
        elif choice == "3":
            withdraw_money_cli(bank,account,pin)
        
        elif choice == "4":
            transaction_history_cli(bank,account,pin)
        
        elif choice == "5":
            update_account_info_cli(bank,account,pin)
        
        elif choice == "6":
           if change_pin_logout_cli(bank,account,pin):
               break

        elif choice == "7":
            if delete_account_cli(bank,account,pin):
                break

        elif choice == "8":
            break
        else:
            print("Invalid choice , try again")
            input("Press enter to continu..")


# MAIN MENU OF CLI

def main_menu_cli():
    bank = BankSystem()
    while True:
        print("=" * 40)
        print("BANK MANAGEMENT SYSTEM")
        print("=" * 40)
        print("1. New Account")
        print("2. Login Account")
        #print("="*10,"ADMINS ONLY")
        #print("3. View All Audit Logs")
        #print("4. View Single Audit Logs")
        #print("5. Clear All Audit Logs")
        #print("6. Clear Single Audit Logs")
        print("5. Exit")

        print("=" * 40)

        choice = input("Enter your choice (1-5):").strip()

        if choice == "1":
            create_account_cli(bank)
        
        elif choice == "2":
            login_account_cli(bank)
        
        elif choice == "5":
            print("Thankyou so much for using our services , do visit again")
            break
        else:
            print("Invalid choice,try again")
            input("Press enter to continue--")





if __name__ == "__main__":
    main_menu_cli()