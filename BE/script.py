from flask import Flask, jsonify, send_file, request, after_this_request
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
import os
import sys
import threading
from graphviz import Digraph
from datetime import datetime
from typing import Optional
from enum import Enum
from decimal import Decimal
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from sqlalchemy import Column, String, DateTime, Integer, Numeric, Boolean, JSON, ForeignKey, LargeBinary, Text, UniqueConstraint, CheckConstraint, text as sql_text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import inspect
from IPython.core.display import display, SVG
import graphviz
from lxml import etree
import os
import io
import re
import fitz
from svglib import svglib
from reportlab.graphics import renderPDF
import time
import signal
import subprocess

time.sleep(1)

Base = declarative_base()
ClassCollection = []
should_restart = False
should_run = True

app = Flask(__name__)
CORS(app)

def generate_data_model_diagram(models, output_file='my_data_model_diagram'):
    # Initialize graph with more advanced visual settings
    dot = graphviz.Digraph(comment='Interactive Data Models', format='svg',
                            graph_attr={'bgcolor': '#EEEEEE', 'rankdir': 'TB', 'splines': 'spline'},
                            node_attr={'shape': 'none', 'fontsize': '12', 'fontname': 'Arial'},
                            edge_attr={'fontsize': '10', 'fontname': 'Arial'})

    # Iterate through each SQLAlchemy model
    for model in models:
        insp = inspect(model)
        name = insp.class_.__name__

        # Create an HTML-like label for each model as a rich table
        label = f'''<
        <TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0">
        <TR><TD COLSPAN="2" BGCOLOR="#3F51B5"><FONT COLOR="white">{name}</FONT></TD></TR>
        '''

        for column in insp.columns:
            constraints = []
            if column.primary_key:
                constraints.append("PK")
            if column.unique:
                constraints.append("Unique")
            if column.index:
                constraints.append("Index")

            constraint_str = ','.join(constraints)
            color = "#BBDEFB"

            label += f'''<TR>
                         <TD BGCOLOR="{color}">{column.name}</TD>
                         <TD BGCOLOR="{color}">{column.type} ({constraint_str})</TD>
                         </TR>'''

        label += '</TABLE>>'

        # Create the node with added hyperlink to detailed documentation
        dot.node(name, label=label, URL=f"http://{name}_details.html")

        # Add relationships with tooltips and advanced styling
        for rel in insp.relationships:
            target_name = rel.mapper.class_.__name__
            tooltip = f"Relation between {name} and {target_name}"
            dot.edge(name, target_name, label=rel.key, tooltip=tooltip, color="#1E88E5", style="dashed")

    # Render the graph to a file and open it
    dot.render(output_file, view=True)

def add_web_font_and_interactivity(input_svg_file, output_svg_file):
    if not os.path.exists(input_svg_file):
        print(f"Error: {input_svg_file} does not exist.")
        return

    parser = etree.XMLParser(remove_blank_text=True)
    try:
        tree = etree.parse(input_svg_file, parser)
    except etree.XMLSyntaxError as e:
        print(f"Error parsing SVG: {e}")
        return

    root = tree.getroot()

    style_elem = etree.Element("style")
    style_elem.text = '''
    @import url("https://fonts.googleapis.com/css?family=Roboto:400,400i,700,700i");
    '''
    root.insert(0, style_elem)

    for elem in root.iter():
        if 'node' in elem.attrib.get('class', ''):
            elem.attrib['class'] = 'table-hover'
        if 'edge' in elem.attrib.get('class', ''):
            source = elem.attrib.get('source')
            target = elem.attrib.get('target')
            elem.attrib['class'] = f'edge-hover edge-from-{source} edge-to-{target}'

    tree.write(output_svg_file, pretty_print=True, xml_declaration=True, encoding='utf-8')

def generate_USERS(options):
    attributes = {
        '__tablename__': 'users',
        'User_ID': Column(String, primary_key=True, index=True),
        'User_Email': Column(String,nullable=False),
        'User_Department': Column(String,nullable=False),
        'User_FirstName': Column(String,nullable=False),
        'User_LastName': Column(String,nullable=False),
    }    
        
    if 'STaRAC' in options:
        attributes['User_LoginLocation'] = Column(String, nullable=False)
        attributes['User_LoginTime'] = Column(DateTime, nullable=False)
        
    if 'RBAC' in options:
        attributes['User_Roles_IDs'] = Column(JSON, ForeignKey('roles.Role_ID'), nullable=False)
    
    if 'ABAC' in options:
        attributes['User_DevLoginID'] = Column(String, ForeignKey('devices.Dev_ID'), index=True)
        attributes['User_NetoginID'] = Column(String, ForeignKey('networks.Net_ID'),index=True)
    
    UsersClass = type('USERS', (Base,), attributes)
    if 'RBAC' in options:
        setattr(UsersClass, 'Role_ID_In', relationship("ROLES", foreign_keys="USERS.User_Roles_IDs"))
        
    if 'ABAC' in options:
        setattr(UsersClass, 'Device_Id', relationship("DEVICES", foreign_keys="USERS.User_DevLoginID"))
        setattr(UsersClass, 'Network_Id', relationship("NETWORKS", foreign_keys="USERS.User_NetoginID"))
    
    ClassCollection.append(UsersClass)
    return UsersClass

def generate_DOCUMENTS(options):
    attributes = {
        '__tablename__': 'documents',
        'Doc_ID': Column(String, primary_key=True, index=True),
        'Doc_Owner_ID': Column(String,nullable=False),
        'Doc_Type': Column(String,nullable=False),
        'Doc_Content': Column(LargeBinary,nullable=False),
    }    
    
    DocumentsClass = type('DOCUMENTS', (Base,), attributes)
        
    if 'STaRAC' in options:
        setattr(DocumentsClass, 'Doc_User_Location', Column(String, nullable=True))
        setattr(DocumentsClass, 'Doc_User_Time', Column(String, nullable=True))
        
    if 'DAC' or 'HBAC' in options:
        setattr(DocumentsClass, 'Doc_Sensitive_Flag', Column(String, nullable=True))
        
    if 'ABAC' or 'HBAC' in options:
        setattr(DocumentsClass, 'Doc_Clasification', Column(Integer, nullable=True))
        setattr(DocumentsClass, 'Doc_Tags', Column(String, nullable=True))
        setattr(DocumentsClass, 'Doc_State', Column(String, nullable=True))
        setattr(DocumentsClass, 'Doc_CreationTimeStamp', Column(DateTime, nullable=True))
        
        
    ClassCollection.append(DocumentsClass)
    return DocumentsClass

def generate_ACTIONS(options, Rubac):
    attributes = {
        '__tablename__': 'actions',
        'Action_ID': Column(String, primary_key=True, index=True),
        'Action_User_ID': Column(String, ForeignKey('users.User_ID'), index=True),
        'Action_Doc_ID': Column(String, ForeignKey('documents.Doc_ID'), index=True),
        'Action_Type': Column(String,nullable=False),
        'Action_Changes': Column(LargeBinary,nullable=False),
        'Action_TimeStamp': Column(DateTime,nullable=False)
    }    
    
    if 'RuBAC' in options and 'others' in Rubac:
        attributes['Action_Approved'] = Column(Boolean, nullable=False)
        attributes['Action_Condition_Id'] = Column(JSON, ForeignKey('conditions.Condition_ID'), nullable=False)
        
    ActionsClass = type('ACTIONS', (Base,), attributes)
    
    setattr(ActionsClass, 'Doc_ID', relationship("DOCUMENTS", foreign_keys='ACTIONS.Action_Doc_ID'))
    setattr(ActionsClass, 'User_ID', relationship("USERS", foreign_keys='ACTIONS.Action_User_ID'))
    
    if 'RuBAC' in options and 'others' in Rubac:
        setattr(ActionsClass, 'Condition_ID', relationship("CONDITIONS", foreign_keys='ACTIONS.Action_Condition_Id'))
        
    ClassCollection.append(ActionsClass)
    return ActionsClass

# DAC

def generate_DOCUMENTS_OWNERSHIP(options):
    attributes = {
        '__tablename__': 'documents_ownership',
        'Do_ID': Column(String, primary_key=True, index=True),
        'Do_Document_ID': Column(String, ForeignKey('documents.Doc_ID'), index=True),
        'Do_Owner_ID': Column(String, ForeignKey('users.User_ID'), index=True),
        'Do_Reciver_ID': Column(String, ForeignKey('users.User_ID'), index=True),
        'Do_Reason': Column(String,nullable=False),
        'Do_Date_Recived': Column(DateTime, nullable=True),
    }    
    
    DocumentsOwnershipClass = type('DOCUMENTS_OWNERSHIP', (Base,), attributes)
    
    setattr(DocumentsOwnershipClass, 'Doc_ID', relationship("DOCUMENTS"))
    setattr(DocumentsOwnershipClass, 'Reciver_ID', relationship("USERS", foreign_keys='DOCUMENTS_OWNERSHIP.Do_Reciver_ID'))
    setattr(DocumentsOwnershipClass, 'Owner_ID', relationship("USERS", foreign_keys='DOCUMENTS_OWNERSHIP.Do_Owner_ID'))

    ClassCollection.append(DocumentsOwnershipClass)
    return DocumentsOwnershipClass

def generate_REPOS_OWNERSHIP(options):
    attributes = {
        '__tablename__': 'repos_ownership',
        'Ro_ID': Column(String, primary_key=True, index=True),
        'Ro_Repo_ID': Column(String, ForeignKey('repos.Repo_ID'), index=True),
        'Ro_Owner_ID': Column(String, ForeignKey('users.User_ID'), index=True),
        'Ro_Reciver_ID': Column(String, ForeignKey('users.User_ID'), index=True),
        'Ro_Reason': Column(String,nullable=False),
        'Ro_Date_Recived': Column(DateTime, nullable=True),
    }    
    
    DocumentsOwnershipClass = type('REPOS_OWNERSHIP', (Base,), attributes)
    
    setattr(DocumentsOwnershipClass, 'Doc_ID', relationship("REPOS"))
    setattr(DocumentsOwnershipClass, 'Reciver_ID', relationship("USERS", foreign_keys='REPOS_OWNERSHIP.Ro_Reciver_ID'))
    setattr(DocumentsOwnershipClass, 'Owner_ID', relationship("USERS", foreign_keys='REPOS_OWNERSHIP.Ro_Owner_ID'))

    ClassCollection.append(DocumentsOwnershipClass)
    return DocumentsOwnershipClass

def generate_DOCUMENTS_ACCESS(options):
    attributes = {
        '__tablename__': 'documents_access',
        'Do_ID': Column(String, primary_key=True, index=True),
        'Do_Document_ID': Column(String, ForeignKey('documents.Doc_ID'), index=True),
        'Do_Giver_ID': Column(String, ForeignKey('users.User_ID'), index=True),
        'Do_Reciver_ID': Column(String, ForeignKey('users.User_ID'), index=True),
        'Do_Reason': Column(String,nullable=False),
        'Do_Date_Recived': Column(DateTime, nullable=True),
        'Do_Acces_Level': Column(Integer),
    }    
    
    DocumentsAccesClass = type('DOCUMENTS_ACCESS', (Base,), attributes)
    
    setattr(DocumentsAccesClass, 'Doc_ID', relationship("DOCUMENTS"))
    setattr(DocumentsAccesClass, 'Reciver_ID', relationship("USERS", foreign_keys='DOCUMENTS_ACCESS.Do_Reciver_ID'))
    setattr(DocumentsAccesClass, 'Giver_ID', relationship("USERS", foreign_keys='DOCUMENTS_ACCESS.Do_Giver_ID'))

    ClassCollection.append(DocumentsAccesClass)
    return DocumentsAccesClass

def generate_REPOS(options):
    attributes = {
        '__tablename__': 'repos',
        'Repo_ID' : Column(String, primary_key=True, index=True),
        'Repo_Description' : Column(JSON,nullable=False),
        'Repo_Owner' : Column(String, ForeignKey('users.User_ID'), index=True)
    }    
    
    DocumentsRepoClass = type('REPOS', (Base,), attributes)
    
    setattr(DocumentsRepoClass, 'Owner_ID', relationship("USERS", foreign_keys="REPOS.Repo_Owner"))
    if 'STaRAC' in options:
        setattr(DocumentsRepoClass, 'Repo_User_Location', Column(String, nullable=True))
        setattr(DocumentsRepoClass, 'Repo_User_Time', Column(String, nullable=True))

         
    ClassCollection.append(DocumentsRepoClass)
    return DocumentsRepoClass


    attributes = {
        '__tablename__': 'doc_ownership',
        'Doh_ID' : Column(String, primary_key=True, index=True),
        'Doh_Document_ID' : Column(String, ForeignKey('documents.Doc_ID'), index=True), 
        'Doh_User_ID' : Column(String, ForeignKey('users.User_ID'), index=True),
        'Doh_Date_Recived' : Column(DateTime, nullable=True),
    }    
    
    RepoOwnershipClass = type('DOCUMENT_OWNERSHIP_HISTORY', (Base,), attributes)
    
    setattr(RepoOwnershipClass, 'Reciver_ID', relationship("USERS"))
    setattr(RepoOwnershipClass, 'Document_ID', relationship("DOCUMENTS"))
        
    ClassCollection.append(RepoOwnershipClass)
    return RepoOwnershipClass
 
def generate_REPO_ACCESS(options):
    attributes = {
        '__tablename__': 'repo_access',
        'Re_ID': Column(String, primary_key=True, index=True),
        'Re_Repo_ID': Column(String, ForeignKey('repos.Repo_ID'), index=True),
        'Re_Giver_ID': Column(String, ForeignKey('users.User_ID'), index=True),
        'Re_Reciver_ID': Column(String, ForeignKey('users.User_ID'), index=True),
        'RE_Reason': Column(String,nullable=False),
        'Re_Date_Recived': Column(DateTime, nullable=True),
        'Re_Access_Leverage': Column(Integer, nullable=True)
        
    }    
    
    RepoAccessClass = type('REPO_ACCESS', (Base,), attributes)
    
    setattr(RepoAccessClass, 'Repo_ID', relationship("REPOS"))
    setattr(RepoAccessClass, 'Giver_ID', relationship("USERS", foreign_keys='REPO_ACCESS.Re_Giver_ID'))
    setattr(RepoAccessClass, 'Reciver_ID', relationship("USERS", foreign_keys='REPO_ACCESS.Re_Reciver_ID'))


    ClassCollection.append(RepoAccessClass)
    return RepoAccessClass

def generate_DOC_TO_REPO(options):
    attributes = {
        '__tablename__': 'doc_to_repo',
        'DTR_ID ' : Column(String, primary_key=True, index=True),
        'DTR_Repo_ID ' : Column(String, ForeignKey('repos.Repo_ID'), index=True),
        'DTR_Doc_ID ' : Column(String, ForeignKey('documents.Doc_ID'), index=True)
    }    
    
    DocToRepoClass = type('DOC_TO_REPO', (Base,), attributes)
    
    setattr(DocToRepoClass, 'Repo_ID', relationship("REPOS"))
    setattr(DocToRepoClass, 'Document_ID', relationship("DOCUMENTS"))
        
    ClassCollection.append(DocToRepoClass)
    return DocToRepoClass

# STaRAC

def generate_LOGIN_HISTORY(options, STaRAC):
    attributes = {
        '__tablename__': 'login',
        'LH_ID' : Column(String, primary_key=True, index=True),
        'LH_user_ID' : Column(String, ForeignKey('users.User_ID'), index=True),
    }    
    
    LoginHistoryClass = type('LOGIN_HISTORY', (Base,), attributes)
    
    setattr(LoginHistoryClass, 'User_ID', relationship("USERS"))
    if 'location' in STaRAC:
        setattr(LoginHistoryClass, 'LH_Location', Column(String, nullable=False))
    if 'time' in STaRAC:
        setattr(LoginHistoryClass, 'LH_Time', Column(DateTime, nullable=False))
        
    ClassCollection.append(LoginHistoryClass)
    return LoginHistoryClass

# RBAC

def generate_ROLES(options):
    attributes = {
        '__tablename__': 'roles',
        'Role_ID' : Column(String, primary_key=True, index=True),
        'Role_Name' : Column(String, nullable=False),
        'Role_Type' : Column(Boolean),
        'Role_Scale_Number' : Column(Integer)
    }    
    
    RolesClass = type('ROLES', (Base,), attributes)
        
    ClassCollection.append(RolesClass)
    return RolesClass

def generate_DOCUMENTS_ROLES(options):
    attributes = {
        '__tablename__': 'documents_roles',
        'Dr_ID' : Column(String, primary_key=True, index=True),
        'Dr_Doc_ID' : Column(String,  ForeignKey('documents.Doc_ID'),  nullable=False),
        'Dr_Role_ID' : Column(String, ForeignKey('roles.Role_ID'), nullable=False)
    }    
    
    DocumentsRolesClass = type('DOCUMENTS_ROLES', (Base,), attributes)
    
    setattr(DocumentsRolesClass, 'Doc_ID', relationship("DOCUMENTS", foreign_keys='DOCUMENTS_ROLES.Dr_Doc_ID'))
    setattr(DocumentsRolesClass, 'Role_ID', relationship("ROLES", foreign_keys='DOCUMENTS_ROLES.Dr_Role_ID'))
        
    ClassCollection.append(DocumentsRolesClass)
    return DocumentsRolesClass

def generate_ROLES_HISTORY(options):
    attributes = {
        '__tablename__': 'roles_history',
        'Rh_ID' : Column(String, primary_key=True, index=True),
        'Rh_User_ID' : Column(String, ForeignKey('users.User_ID'), nullable=False),
        'Rh_Role_ID' : Column(String, ForeignKey('roles.Role_ID'), nullable=False),
        'Rh_Info' : Column(JSON)
    }    
    
    RoleshHistoryClass = type('ROLES_HISTORY', (Base,), attributes)
    setattr(RoleshHistoryClass, 'User_ID', relationship("USERS", foreign_keys='ROLES_HISTORY.Rh_User_ID'))
    setattr(RoleshHistoryClass, 'Role_ID', relationship("ROLES", foreign_keys='ROLES_HISTORY.Rh_Role_ID'))
    ClassCollection.append(RoleshHistoryClass)
    return RoleshHistoryClass   

def generate_OPERATIONS(options):
    attributes = {
        '__tablename__': 'operations',
        'Operation_ID' : Column(String, primary_key=True, index=True),
        'Operation_Name' : Column(String, nullable=False),
        'Operation_Description' : Column(String, nullable=False)
    }    
    
    OperationClass = type('OPERATIONS', (Base,), attributes)
    ClassCollection.append(OperationClass)
    return OperationClass   

def generate_OPERATIONS_DOCS(options):
    attributes = {
        '__tablename__': 'operations_docs',
        'Op_ID' : Column(String, primary_key=True, index=True),
        'Op_Doc_ID' : Column(String, ForeignKey('documents.Doc_ID'), nullable=False),
        'Op_Role_ID' : Column(String, ForeignKey('roles.Role_ID'), nullable=False),
        'Op_Operation_ID' : Column(String, ForeignKey('operations.Operation_ID'), nullable=False),
        'Op_Description' : Column(String)
    }    
    
    OperationDocsClass = type('OPERATION_DOCS', (Base,), attributes)
    setattr(OperationDocsClass, 'Doc_ID', relationship("DOCUMENTS", foreign_keys='OPERATION_DOCS.Op_Doc_ID'))
    setattr(OperationDocsClass, 'Role_ID', relationship("ROLES", foreign_keys='OPERATION_DOCS.Op_Role_ID'))
    setattr(OperationDocsClass, 'Operation_ID', relationship("OPERATIONS", foreign_keys='OPERATION_DOCS.Op_Operation_ID'))
    ClassCollection.append(OperationDocsClass)
    return OperationDocsClass   

# HBAC

def generate_USERS_FLAGS(options):
    attributes = {
        '__tablename__': 'user_flags',
        'UF_ID' : Column(String, primary_key=True, index=True),
        'UF_User_ID' : Column(String, ForeignKey('users.User_ID'), index=True),
        'UF_TimeStamp' : Column(DateTime, nullable=False),
        'UF_FlagType' : Column(String, nullable=False),
        'UF_Description' : Column(String, nullable=False)
    }    
    
    UserActivityClass = type('USER_FLAGS', (Base,), attributes)
    
    setattr(UserActivityClass, 'User_ID', relationship("USERS", foreign_keys='USER_FLAGS.UF_User_ID'))

    ClassCollection.append(UserActivityClass)
    return UserActivityClass
    
def generate_USERS_ACTIVITY(options):
    attributes = {
        '__tablename__': 'user_activity',
        'UA_ID' : Column(String, primary_key=True, index=True),
        'UA_User_ID' : Column(String, ForeignKey('users.User_ID'), index=True),
        'UA_TimeStamp' : Column(DateTime, nullable=False),
        'UA_ActionType' : Column(String, nullable=False),
        'UA_Description' : Column(String, nullable=False)
    }    
    
    UserActivityClass = type('USER_ACTIVITY', (Base,), attributes)
    
    setattr(UserActivityClass, 'User_ID', relationship("USERS", foreign_keys='USER_ACTIVITY.UA_User_ID'))

    ClassCollection.append(UserActivityClass)
    return UserActivityClass

# ABAC

def generate_NETWORKS(options):
    attributes = {
        '__tablename__': 'networks',
        'Net_ID' : Column(String, primary_key=True, index=True),
        'Net_Name' : Column(String, nullable=False),
        'UF_Type' : Column(Integer, nullable=False),
    }    
    
    NetworksActivityClass = type('NETWORKS', (Base,), attributes)
    ClassCollection.append(NetworksActivityClass)
    return NetworksActivityClass
    
def generate_DEVICES(options):
    attributes = {
        '__tablename__': 'devices',
        'Dev_ID' : Column(String, primary_key=True, index=True),
        'Dev_Name' : Column(String, nullable=False),
        'Dev_Type' : Column(Integer, nullable=False),
        'Dev_OS' : Column(Integer, nullable=False),
    }    
    
    NetworksActivityClass = type('DEVICES', (Base,), attributes)
    ClassCollection.append(NetworksActivityClass)
    return NetworksActivityClass

def generate_PROJECTS(options):
    attributes = {
        '__tablename__': 'projects',
        'Pr_ID' : Column(String, primary_key=True, index=True),
        'Pr_Name' : Column(String, nullable=False),
        'Pr_Owner' : Column(String, ForeignKey('users.User_ID'), index=True),
        'Pr_Department' : Column(Integer, nullable=False),
    }    
    
    ProjectsClass = type('PROJECTS', (Base,), attributes)
    setattr(ProjectsClass, 'Owner_ID', relationship("USERS", foreign_keys='PROJECTS.Pr_Owner'))
    ClassCollection.append(ProjectsClass)
    return ProjectsClass

def generate_PROJECTS_DOCUMENTS(options):
    attributes = {
        '__tablename__': 'projects_documents',
        'Pd_ID' : Column(String, primary_key=True, index=True),
        'Pr_Proj_ID' : Column(String, ForeignKey('projects.Pr_ID'), index=True),
        'Pr_Doc_ID' : Column(String, ForeignKey('documents.Doc_ID'), index=True),
        'Pr_AddedBy' : Column(String, ForeignKey('users.User_ID'), index=True),
        'Pr_AddedTime' : Column(DateTime, nullable=False),
    }    
    
    ProjectsDocClass = type('PROJECTS_DOCUMENTS', (Base,), attributes)
    setattr(ProjectsDocClass, 'Doc_ID', relationship("DOCUMENTS", foreign_keys='PROJECTS_DOCUMENTS.Pr_Doc_ID'))
    setattr(ProjectsDocClass, 'AddedBy_User_ID', relationship("USERS", foreign_keys='PROJECTS_DOCUMENTS.Pr_AddedBy'))
    setattr(ProjectsDocClass, 'Project_ID', relationship("PROJECTS", foreign_keys='PROJECTS_DOCUMENTS.Pr_Proj_ID'))
    ClassCollection.append(ProjectsDocClass)
    return ProjectsDocClass

# PBAC

def generate_COMPANY(options):
    attributes = {
        '__tablename__': 'company',
        'Company_ID' : Column(String, primary_key=True, index=True),
        'Company_Name' : Column(String),
        'Companmy_Descripion' : Column(String)
    }    
    
    CompanyClass = type('COMPANY', (Base,), attributes)
    
    ClassCollection.append(CompanyClass)
    return CompanyClass

def generate_DEPARTMENT(options, PBAC):
    attributes = {
        '__tablename__': 'department',
        'Dep_ID' : Column(String, primary_key=True, index=True),
        'Dep_Name' : Column(String, nullable=False),
        'Dep_Manager' : Column(String, ForeignKey('users.User_ID'), index=True),
        'Companmy_Descripion' : Column(String)
    }    
    
    if 'company' in PBAC:
        attributes['Dep_Company_ID'] = Column(String, ForeignKey('company.Company_ID'), index=True)
    
    DepartmentClass = type('DEPARTMENT', (Base,), attributes)
    
    setattr(DepartmentClass, 'Manager', relationship("USERS", foreign_keys='DEPARTMENT.Dep_Manager'))
    if 'company' in PBAC:
        setattr(DepartmentClass, 'Dep_Company', relationship("COMPANY", foreign_keys='DEPARTMENT.Dep_Company_ID'))
    
    ClassCollection.append(DepartmentClass)
    return DepartmentClass

def generate_DOC_DEPARTMENT(options):
    attributes = {
        '__tablename__': 'doc_department',
        'Dd_ID' : Column(String, primary_key=True, index=True),
        'Dd_Document_ID' : Column(String, ForeignKey('documents.Doc_ID'), index=True),
        'Dd_Department_ID': Column(String, ForeignKey('department.Dep_ID'), index=True),
        'Dd_Added_By' : Column(String, ForeignKey('users.User_ID'), index=True)
    }    
    
    DocDepartmentClass = type('DOC_DEPARTMENT', (Base,), attributes)
    
    setattr(DocDepartmentClass, 'Doc_Id', relationship("DOCUMENTS", foreign_keys='DOC_DEPARTMENT.Dd_Document_ID'))
    setattr(DocDepartmentClass, 'Department_ID', relationship("DEPARTMENT", foreign_keys='DOC_DEPARTMENT.Dd_Department_ID'))
    setattr(DocDepartmentClass, 'Added_By', relationship("USERS", foreign_keys='DOC_DEPARTMENT.Dd_Added_By'))
    
    ClassCollection.append(DocDepartmentClass)
    return DocDepartmentClass

def generate_DOC_COMPANY(options, PBAC):
    attributes = {
        '__tablename__': 'doc_department',
        'Dc_ID' : Column(String, primary_key=True, index=True),
        'Dc_Document_ID' : Column(String, ForeignKey('documents.Doc_ID'), index=True),
        'Dc_Added_By' : Column(String, ForeignKey('users.User_ID'), index=True)
    }    
    
    if 'company' in PBAC:
        attributes['Dc_Company_ID'] = Column(String, ForeignKey('company.Company_ID'), index=True)    
    
    DocCompanyClass = type('DOC_COMPANY', (Base,), attributes)
    
    setattr(DocCompanyClass, 'Doc_Id', relationship("DOCUMENTS", foreign_keys='DOC_COMPANY.Dc_Document_ID'))
    setattr(DocCompanyClass, 'Added_By', relationship("USERS", foreign_keys='DOC_COMPANY.Dc_Added_By'))
    
    if 'company' in PBAC:
        setattr(DocCompanyClass, 'Company_ID', relationship("COMPANY", foreign_keys='DOC_COMPANY.Dc_Company_ID'))
    
    ClassCollection.append(DocCompanyClass)
    return DocCompanyClass

# RuBAC
def generate_PERMISSIONS(options):
    attributes = {
        '__tablename__': 'permissions',
        'Permission_ID': Column(String, primary_key=True, index=True),
        'Permission_Name': Column(String, nullable=False),
        'Permission_Description': Column(String, nullable=False),
        'Permission_CreationTime': Column(DateTime, nullable=False),
        'Permission_Active_Status': Column(Boolean)
    }
    PermissionsClass = type('PERMISSIONS', (Base,), attributes)
    ClassCollection.append(PermissionsClass)
    return PermissionsClass

def generate_USER_PERMISSIONS(options):
    attributes = {
        '__tablename__': 'user_permissions',
        'Up_ID' : Column(String, primary_key=True, index=True),
        'Up_User_ID': Column(String, ForeignKey('users.User_ID'), index=True),
        'Up_Giver_ID': Column(String, ForeignKey('users.User_ID'), index=True),
        'Up_Permission_ID': Column(String, ForeignKey('permissions.Permission_ID'), index=True),
        'Up_Description': Column(String),
        'Up_TimeStamp': Column(DateTime),
    }
    UserPermissionsClass = type('USER_PERMISSIONS', (Base,), attributes)
    setattr(UserPermissionsClass, 'User_ID', relationship("USERS", foreign_keys='USER_PERMISSIONS.Up_User_ID'))
    setattr(UserPermissionsClass, 'Giver_ID', relationship("USERS", foreign_keys='USER_PERMISSIONS.Up_Giver_ID'))
    setattr(UserPermissionsClass, 'Permission_ID', relationship("PERMISSIONS", foreign_keys='USER_PERMISSIONS.Up_Permission_ID'))
    ClassCollection.append(UserPermissionsClass)
    return UserPermissionsClass

def generate_CONDITIONS(options):
    attributes = {
        '__tablename__': 'conditions',
        'Condition_ID': Column(String, primary_key=True, index=True),
        'Condition_Name': Column(String, nullable=False),
        'Condition_Type': Column(String, nullable=False), 
        'Condition_Description': Column(String, nullable=False),
        'Condition_Creator': Column(String, ForeignKey('users.User_ID'), primary_key=True),
    }
    ConditionsClass = type('CONDITIONS', (Base,), attributes)
    setattr(ConditionsClass, 'Condition_Creator_ID', relationship("USERS", foreign_keys='CONDITIONS.Condition_Creator'))
    ClassCollection.append(ConditionsClass)
    return ConditionsClass

def generate_PERMISSION_CONDITIONS(options, RuBAC):
    attributes = {
        '__tablename__': 'permission_conditions',
        'Pc_ID': Column(String, primary_key=True, index=True),
        'Pc_Condition_ID': Column(String, ForeignKey('conditions.Condition_ID'), primary_key=True),
        'Pc_Permission_ID' : Column(String, ForeignKey('permissions.Permission_ID'), primary_key=True)
    }


    PermissionConditionsClass = type('PERMISSION_CONDITIONS', (Base,), attributes)

    setattr(PermissionConditionsClass, 'Permission_ID', relationship("PERMISSIONS", foreign_keys='PERMISSION_CONDITIONS.Pc_Permission_ID'))
    setattr(PermissionConditionsClass, 'Condition_ID', relationship("CONDITIONS", foreign_keys='PERMISSION_CONDITIONS.Pc_Condition_ID'))
    
    
    ClassCollection.append(PermissionConditionsClass)
    return PermissionConditionsClass




def generate_diagram():
    output_file_name = 'my_data_model_diagram'
    svg_file = 'my_data_model_diagram.svg'
    png_file = 'output.png'

    generate_data_model_diagram(ClassCollection, output_file_name)
    display(SVG(filename=svg_file))

    drawing = svglib.svg2rlg(path=svg_file)
    pdf = renderPDF.drawToString(drawing)

    doc = fitz.Document(stream=pdf)
    pix = doc.load_page(0).get_pixmap(alpha=True, dpi=300)
    pix.save(png_file)
    with open(png_file, "rb") as f:
            png_blob = f.read()

    return png_blob

@app.route('/er-diagram', methods=['POST'])
def get_er_diagram():
    global should_restart
    data = request.json
    options = data.get('options', [])
    STaRAC = data.get('STaRAC', [])
    DAC_Files = data.get('DAC_Files', [])
    DAC_Types = data.get('DAC_Types', [])
    RBAC = data.get('RBAC', [])
    HBAC = data.get('HBAC', [])
    ABAC = data.get('ABAC', [])
    PBAC = data.get('PBAC', [])
    RuBAC = data.get('RuBAC', [])

    print(options)
    
    if 'ABAC' in options and 'user' in ABAC:
        generate_DEVICES(options)
        generate_NETWORKS(options)
        
    if 'RuBAC' in options and 'others' in RuBAC:
        generate_CONDITIONS(options)
            
    generate_USERS(options)
    generate_DOCUMENTS(options)
    generate_ACTIONS(options, RuBAC)
    
    if 'HBAC' in options:
        if 'flag' in HBAC:
            generate_USERS_FLAGS(options)
        if 'activity' in HBAC:
            generate_USERS_ACTIVITY(options)
    
    
    if 'ABAC' in options and 'document' in ABAC:
        generate_PROJECTS(options)
        generate_PROJECTS_DOCUMENTS(options)
    
    if 'DAC' in options:
        if 'document' in DAC_Files:
            if 'ownership' in DAC_Types:
                generate_DOCUMENTS_OWNERSHIP(options)
            if 'access' in DAC_Types:
                generate_DOCUMENTS_ACCESS(options)
        if 'repo' in DAC_Files:
            generate_REPOS(options)
            generate_DOC_TO_REPO(options)
            if 'ownership' in DAC_Types:
                generate_REPOS_OWNERSHIP(options)
            if 'access' in DAC_Types:
                generate_REPO_ACCESS(options)
        
    if 'STaRAC' in options:
        generate_LOGIN_HISTORY(options, STaRAC)
        
    if 'RBAC' in options:
        generate_ROLES(options)
        if 'access' in RBAC:
            generate_DOCUMENTS_ROLES(options)
        if 'operations' in RBAC:
            generate_OPERATIONS(options)
            generate_OPERATIONS_DOCS(options)
            
    if 'PBAC' in options:
        if 'company' in PBAC:
            generate_COMPANY(options)
            if 'department' not in PBAC:
                generate_DOC_COMPANY(options, PBAC)
        if 'department' in PBAC:
            generate_DEPARTMENT(options, PBAC)
            generate_DOC_DEPARTMENT(options)
            
    if 'RuBAC' in options:
        if 'permissions' in RuBAC:
            generate_PERMISSIONS(options)
            generate_USER_PERMISSIONS(options)
            if 'others' in RuBAC:
                 generate_PERMISSION_CONDITIONS(options, RuBAC)    
             
            
    def restart(response):
        if should_restart:
            threading.Thread(target=restart_script).start()
        return response
    
    png_blob = generate_diagram()
    
    @after_this_request
    def restart(response):
        # Pornește un thread care să repornească scriptul
        threading.Thread(target=restart_script).start()
        return response
    
    return send_file(io.BytesIO(png_blob), mimetype='image/png', as_attachment=True, download_name='output.png')
    
def restart_script():
    """Solicită restartarea scriptului principal."""
    global should_run
    time.sleep(1)  # Delay scurt pentru a permite trimiterea completă a răspunsului
    should_run = False  # Setează flag-ul pentru a opri bucla principală
    subprocess.Popen([sys.executable] + sys.argv)  # Lansează un nou proces
    os._exit(0)  # Termină procesul curent imediat

def stop_server(signum, frame):
    global should_run
    should_run = False
    func = request.environ.get('werkzeug.server.shutdown')
    if func:
        func()
    print("Server stopped by user.")
    os._exit(0)  # Oprește scriptul complet
    
def run_server():
    global should_run
    while should_run:
        try:
            app.run(debug=True)
        except OSError as e:
            if e.errno != 10038:  # Ignorăm doar eroarea specifică de socket
                raise
        if not should_restart:
            break

if __name__ == '__main__':
    signal.signal(signal.SIGINT, stop_server)
    run_server()
