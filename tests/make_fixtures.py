#!/usr/bin/env python3
"""Builds three synthetic UiPath handover packages with known ground truth."""
import os, shutil, subprocess, sys, zipfile, json
from openpyxl import Workbook
from docx import Document

OUT = sys.argv[1]
shutil.rmtree(OUT, ignore_errors=True)
NS = ('xmlns="http://schemas.microsoft.com/netfx/2009/xaml/activities" '
      'xmlns:ui="http://schemas.uipath.com/workflow/activities" '
      'xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" '
      'xmlns:sap2010="http://schemas.microsoft.com/netfx/2010/xaml/activities/presentation" '
      'xmlns:scg="clr-namespace:System.Collections.Generic;assembly=mscorlib" '
      'xmlns:sd="clr-namespace:System.Data;assembly=System.Data"')


def xaml(cls, members, body):
    m = "".join(f'<x:Property Name="{n}" Type="{t}" />' for n, t in members)
    return f'<Activity x:Class="{cls}" {NS}>\n<x:Members>{m}</x:Members>\n{body}\n</Activity>\n'


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)


def xlsx(path, sheets):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in sheets.items():
        ws = wb.create_sheet(name)
        for r in rows:
            ws.append(r)
    wb.save(path)


def zipdir(src, dst, encode=False):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(src):
            for f in fs:
                p = os.path.join(d, f)
                arc = os.path.relpath(p, src).replace(os.sep, "/")
                if encode:
                    arc = arc.replace(" ", "%20").replace("(", "%28").replace(")", "%29").replace("&", "%26")
                z.write(p, arc)


Q = "&quot;"

# ---------------------------------------------------------------- CASE A
def case_a():
    base = os.path.join(OUT, "case_a_sales_invoice", "received")
    tmp = os.path.join(OUT, "_tmp_a")
    p = os.path.join(tmp, "pkg", "lib", "net45")
    w(os.path.join(p, "project.json"), json.dumps({
        "name": "SalesInvoiceProcessing", "description": "Posts approved sales invoices to SAP",
        "main": "Main.xaml",
        "dependencies": {"UiPath.Excel.Activities": "[2.9.3]", "UiPath.Mail.Activities": "[1.9.3]",
                         "UiPath.System.Activities": "[20.10.1]", "UiPath.UIAutomation.Activities": "[20.10.6]",
                         "Contoso.Finance.Helpers": "[1.2.0]"},
        "schemaVersion": "4.0", "studioVersion": "20.10.2.0", "projectVersion": "1.0.23",
        "runtimeOptions": {"autoDispose": False, "isPausable": True, "requiresUserInteraction": True},
        "designOptions": {"projectProfile": "Developement", "outputType": "Process"},
        "expressionLanguage": "VisualBasic", "entryPoints": [{"filePath": "Main.xaml", "uniqueId": "a1"}]}, indent=2))
    w(os.path.join(p, "Main.xaml"), xaml("Main", [], f'''
<Sequence DisplayName="Main">
  <ui:InvokeWorkflowFile DisplayName="Init - load settings" WorkflowFileName="Framework\\InitAllSettings.xaml" />
  <ui:InvokeWorkflowFile DisplayName="Login to SAP" WorkflowFileName="Login.xaml" />
  <ui:InvokeWorkflowFile DisplayName="Get input rows" WorkflowFileName="Get Input.xaml" />
  <ui:ForEachRow DisplayName="For each invoice row" DataTable="[dtInput]">
    <ui:ForEachRow.Body><ActivityAction x:TypeArguments="sd:DataRow"><Sequence DisplayName="Body">
      <TryCatch DisplayName="Try process one invoice">
        <TryCatch.Try>
          <ui:RetryScope DisplayName="Retry processing" NumberOfRetries="3" RetryInterval="00:00:05">
            <ui:RetryScope.ActivityBody><ActivityAction><Sequence DisplayName="Process with retry">
              <ui:InvokeWorkflowFile DisplayName="Process invoice" WorkflowFileName="Process.xaml" />
            </Sequence></ActivityAction></ui:RetryScope.ActivityBody>
          </ui:RetryScope>
        </TryCatch.Try>
        <TryCatch.Catches>
          <Catch x:TypeArguments="ui:BusinessRuleException"><ActivityAction x:TypeArguments="ui:BusinessRuleException"><Sequence DisplayName="Business exception">
            <Assign DisplayName="Set status Skipped"><Assign.To><OutArgument x:TypeArguments="x:Object">[row({Q}Status{Q})]</OutArgument></Assign.To><Assign.Value><InArgument x:TypeArguments="x:Object">[{Q}Skipped{Q}]</InArgument></Assign.Value></Assign>
            <ui:LogMessage DisplayName="Log business exception" Level="Warn" Message="[{Q}BE: {Q} + row({Q}InvoiceNo{Q}).ToString + {Q} - {Q} + exception.Message]" />
          </Sequence></ActivityAction></Catch>
          <Catch x:TypeArguments="s:Exception"><ActivityAction x:TypeArguments="s:Exception"><Sequence DisplayName="System exception">
            <ui:TakeScreenshot DisplayName="Take screenshot" />
            <Assign DisplayName="Set status Failed"><Assign.To><OutArgument x:TypeArguments="x:Object">[row({Q}Status{Q})]</OutArgument></Assign.To><Assign.Value><InArgument x:TypeArguments="x:Object">[{Q}Failed{Q}]</InArgument></Assign.Value></Assign>
            <ui:InvokeWorkflowFile DisplayName="Re-login after failure" WorkflowFileName="Login.xaml" />
          </Sequence></ActivityAction></Catch>
        </TryCatch.Catches>
      </TryCatch>
    </Sequence></ActivityAction></ui:ForEachRow.Body>
  </ui:ForEachRow>
  <ui:ExcelWriteRange DisplayName="Write output report" WorkbookPath="[Config({Q}OutputFolder{Q}).ToString + {Q}\\Invoice_Result_{Q} + Now.ToString({Q}yyyyMM{Q}) + {Q}.xlsx{Q}]" SheetName="Result" DataTable="[dtInput]" />
  <ui:MoveFile DisplayName="Archive input file" Path="[strInputFile]" Destination="[Config({Q}ArchiveFolder{Q}).ToString]" />
  <ui:InvokeWorkflowFile DisplayName="Send summary mail" WorkflowFileName="Send Notification.xaml" />
  <ui:CommentOut DisplayName="Comment Out - old upload">
    <ui:CommentOut.Body><Sequence DisplayName="Ignored Activities">
      <ui:InvokeWorkflowFile DisplayName="Upload result to FTP (old)" WorkflowFileName="LegacyUpload.xaml" />
    </Sequence></ui:CommentOut.Body>
  </ui:CommentOut>
</Sequence>'''.replace('xmlns:sd=', 'xmlns:s="clr-namespace:System;assembly=mscorlib" xmlns:sd=')).replace(
        'xmlns:sd=', 'xmlns:s="clr-namespace:System;assembly=mscorlib" xmlns:sd=', 1))
    w(os.path.join(p, "Framework", "InitAllSettings.xaml"), xaml("InitAllSettings",
        [("in_ConfigFile", "InArgument(x:String)"), ("out_Config", "OutArgument(scg:Dictionary(x:String, x:Object))")], f'''
<Sequence DisplayName="InitAllSettings">
  <ui:ReadRange DisplayName="Read Settings sheet" WorkbookPath="Data\\Config.xlsx" SheetName="Settings" DataTable="[dtSettings]" />
  <ui:ReadRange DisplayName="Read Constants sheet" WorkbookPath="Data\\Config.xlsx" SheetName="Constants" DataTable="[dtConstants]" />
  <ui:ReadRange DisplayName="Read country mapping" WorkbookPath="[out_Config({Q}MappingFile{Q}).ToString]" SheetName="Mapping" DataTable="[dtMapping]" />
</Sequence>'''))
    w(os.path.join(p, "Login.xaml"), xaml("Login", [], f'''
<Sequence DisplayName="Login">
  <ui:GetRobotCredential DisplayName="Get SAP credential" AssetName="SAP_PRD_Credential" Username="[strUser]" Password="[secPwd]" />
  <ui:OpenApplication DisplayName="Open SAP Logon" FileName="C:\\Program Files (x86)\\SAP\\FrontEnd\\SAPgui\\saplogon.exe" Selector="&lt;wnd app='saplogon.exe' cls='#32770' title='SAP Logon 760' /&gt;" />
  <ui:TypeInto DisplayName="Type user" Text="[strUser]" Selector="&lt;wnd app='saplogon.exe' title='SAP' /&gt;&lt;sap id='usr/txtRSYST-BNAME' /&gt;" />
  <ui:TypeSecureText DisplayName="Type password" SecureText="[secPwd]" Selector="&lt;wnd app='saplogon.exe' title='SAP' /&gt;&lt;sap id='usr/pwdRSYST-BCODE' /&gt;" />
</Sequence>'''))
    w(os.path.join(p, "Get Input.xaml"), xaml("GetInput", [("out_dtInput", "OutArgument(sd:DataTable)")], f'''
<Sequence DisplayName="Get Input">
  <Assign DisplayName="Build input file name"><Assign.To><OutArgument x:TypeArguments="x:String">[strInputFile]</OutArgument></Assign.To><Assign.Value><InArgument x:TypeArguments="x:String">[Config({Q}InputFolder{Q}).ToString + {Q}\\Input_{Q} + Now.ToString({Q}MMM{Q}) + {Q}.xlsx{Q}]</InArgument></Assign.Value></Assign>
  <If DisplayName="Input file exists?" Condition="[Not System.IO.File.Exists(strInputFile)]"><If.Then><Throw DisplayName="Throw - input missing" Exception="[New System.IO.FileNotFoundException({Q}Input file not found{Q})]" /></If.Then></If>
  <ui:ReadRange DisplayName="Read invoices" WorkbookPath="[strInputFile]" SheetName="Invoices" DataTable="[out_dtInput]" />
  <ui:RemoveDuplicateRows DisplayName="Remove duplicate rows" DataTable="[out_dtInput]" />
</Sequence>'''))
    w(os.path.join(p, "Process.xaml"), xaml("Process", [("in_Row", "InArgument(sd:DataRow)")], f'''
<Sequence DisplayName="Process">
  <If DisplayName="Status is Approved?" Condition="[in_Row({Q}ApprovalStatus{Q}).ToString.Trim &lt;&gt; {Q}Approved{Q}]"><If.Then><Throw DisplayName="Throw BRE - not approved" Exception="[New BusinessRuleException({Q}Invoice not approved{Q})]" /></If.Then></If>
  <If DisplayName="Country in scope?" Condition="[Not {{{Q}SG{Q},{Q}MY{Q}}}.Contains(in_Row({Q}Country{Q}).ToString)]"><If.Then><Throw DisplayName="Throw BRE - country out of scope" Exception="[New BusinessRuleException({Q}Country not in scope{Q})]" /></If.Then></If>
  <If DisplayName="Amount above threshold?" Condition="[CDec(in_Row({Q}Amount{Q})) &gt; CDec(Config({Q}AmountThreshold{Q}))]"><If.Then><Throw DisplayName="Throw BRE - above threshold" Exception="[New BusinessRuleException({Q}Amount above threshold - manual posting required{Q})]" /></If.Then></If>
  <ui:InvokeWorkflowFile DisplayName="Validate record" WorkflowFileName="Business Rules\\Validate Record.xaml" />
  <ui:LookupDataTable DisplayName="Lookup SAP company code" DataTable="[dtMapping]" LookupValue="[in_Row({Q}Country{Q}).ToString]" LookupColumnName="CountryCode" TargetColumnName="SAPCompanyCode" CellValue="[strCompanyCode]" />
  <If DisplayName="Mapping found?" Condition="[String.IsNullOrEmpty(strCompanyCode)]"><If.Then><Assign DisplayName="Default company code"><Assign.To><OutArgument x:TypeArguments="x:String">[strCompanyCode]</OutArgument></Assign.To><Assign.Value><InArgument x:TypeArguments="x:String">["1000"]</InArgument></Assign.Value></Assign></If.Then></If>
  <Assign DisplayName="Build posting text"><Assign.To><OutArgument x:TypeArguments="x:String">[strText]</OutArgument></Assign.To><Assign.Value><InArgument x:TypeArguments="x:String">[in_Row({Q}InvoiceNo{Q}).ToString + {Q}-{Q} + CDate(in_Row({Q}InvoiceDate{Q})).ToString({Q}dd.MM.yyyy{Q})]</InArgument></Assign.Value></Assign>
  <ui:TypeInto DisplayName="Enter transaction FB60" Text="/nFB60[k(enter)]" Selector="&lt;wnd app='saplogon.exe' cls='SAP_FRONTEND_SESSION' title='SAP Easy Access*' /&gt;&lt;sap id='tbar[0]/okcd' /&gt;" />
  <ui:TypeInto DisplayName="Type company code" Text="[strCompanyCode]" Selector="&lt;wnd app='saplogon.exe' title='Enter Vendor Invoice*' /&gt;&lt;sap id='usr/ctxtBKPF-BUKRS' /&gt;" />
  <ui:TypeInto DisplayName="Type amount" Text="[Math.Round(CDec(in_Row({Q}Amount{Q})), 2).ToString]" Selector="&lt;wnd app='saplogon.exe' title='Enter Vendor Invoice*' /&gt;&lt;sap id='usr/txtINVFO-WRBTR' /&gt;" />
  <ui:Click DisplayName="Click Post" Selector="&lt;wnd app='saplogon.exe' title='Enter Vendor Invoice*' /&gt;&lt;sap id='tbar[0]/btn[11]' idx='2' /&gt;" />
  <ui:GetText DisplayName="Get SAP document number" Value="[strDocNo]" Selector="&lt;wnd app='saplogon.exe' title='Enter Vendor Invoice*' /&gt;&lt;sap id='sbar/pane[0]' /&gt;" />
  <Assign DisplayName="Write SAP doc no to row"><Assign.To><OutArgument x:TypeArguments="x:Object">[in_Row({Q}SAPDocNo{Q})]</OutArgument></Assign.To><Assign.Value><InArgument x:TypeArguments="x:Object">[System.Text.RegularExpressions.Regex.Match(strDocNo, {Q}\\d{{10}}{Q}).Value]</InArgument></Assign.Value></Assign>
  <Assign DisplayName="Set status Posted"><Assign.To><OutArgument x:TypeArguments="x:Object">[in_Row({Q}Status{Q})]</OutArgument></Assign.To><Assign.Value><InArgument x:TypeArguments="x:Object">[{Q}Posted{Q}]</InArgument></Assign.Value></Assign>
</Sequence>'''))
    w(os.path.join(p, "Business Rules", "Validate Record.xaml"), xaml("ValidateRecord", [("in_Row", "InArgument(sd:DataRow)")], f'''
<Sequence DisplayName="Validate Record">
  <If DisplayName="Vendor ID missing?" Condition="[String.IsNullOrWhiteSpace(in_Row({Q}VendorID{Q}).ToString)]"><If.Then><Throw DisplayName="Throw BRE - vendor missing" Exception="[New BusinessRuleException({Q}Vendor ID missing{Q})]" /></If.Then></If>
  <If DisplayName="Invoice date older than 90 days?" Condition="[(Now - CDate(in_Row({Q}InvoiceDate{Q}))).TotalDays &gt; 90]"><If.Then><Throw DisplayName="Throw BRE - invoice too old" Exception="[New BusinessRuleException({Q}Invoice older than 90 days{Q})]" /></If.Then></If>
</Sequence>'''))
    w(os.path.join(p, "Send Notification.xaml"), xaml("SendNotification", [], f'''
<Sequence DisplayName="Send Notification">
  <ui:SendMail DisplayName="Send SMTP summary mail" Server="smtp.contoso-fin.example" Port="587" Email="rpa.bot@contoso-fin.example" Password="Sm7p!Secret99" To="[Config({Q}MailTo{Q}).ToString]" Cc="finance.lead@contoso-fin.example" Subject="[{Q}Sales Invoice Posting - {Q} + Now.ToString({Q}dd MMM yyyy{Q})]" Body="[strBody]" />
</Sequence>'''))
    w(os.path.join(p, "LegacyUpload.xaml"), xaml("LegacyUpload", [], '''
<Sequence DisplayName="LegacyUpload">
  <ui:InvokePowerShell DisplayName="Upload via FTP script" CommandText="\\\\fileserver01\\rpa\\scripts\\ftp_upload.ps1" />
</Sequence>'''))
    w(os.path.join(p, "Old_Process_Backup.xaml"), xaml("OldProcess", [], f'''
<Sequence DisplayName="Old Process">
  <If DisplayName="Country SG only" Condition="[in_Row({Q}Country{Q}).ToString = {Q}SG{Q}]" />
  <ui:TypeInto DisplayName="Enter transaction FB01" Text="/nFB01" Selector="&lt;wnd app='saplogon.exe' title='SAP Easy Access*' /&gt;&lt;sap id='tbar[0]/okcd' /&gt;" />
</Sequence>'''))
    cfg = lambda thr, mail: {"Settings": [["Name", "Value", "Description"],
        ["InputFolder", r"\\fileserver01\finance\SalesInvoices\PROD\Input", ""],
        ["OutputFolder", r"\\fileserver01\finance\SalesInvoices\PROD\Output", ""],
        ["ArchiveFolder", r"\\fileserver01\finance\SalesInvoices\PROD\Archive", ""],
        ["MappingFile", r"\\fileserver01\finance\SalesInvoices\PROD\Reference\CountryMapping.xlsx", ""],
        ["MailTo", mail, ""], ["FTPServer", "ftp.contoso-fin.example", "legacy"],
        ["OrchestratorQueueName", "SalesInvoiceQueue", ""]],
        "Constants": [["Name", "Value", "Description"], ["AmountThreshold", thr, ""], ["MaxRetryNumber", 2, ""]]}
    xlsx(os.path.join(p, "Data", "Config.xlsx"), cfg(100000, "ap.team@contoso-fin.example"))
    w(os.path.join(tmp, "pkg", "SalesInvoiceProcessing.nuspec"),
      '<?xml version="1.0"?><package><metadata><id>SalesInvoiceProcessing</id><version>1.0.23</version>'
      '<authors>RPA COE</authors><description>Posts approved sales invoices to SAP</description></metadata></package>')
    zipdir(os.path.join(tmp, "pkg"), os.path.join(base, "SalesInvoiceProcessing.1.0.23.nupkg"), encode=True)

    r = os.path.join(tmp, "ref", "Reference Files")
    xlsx(os.path.join(r, "Config.xlsx"), cfg(100000, "ap.team@contoso-fin.example"))
    shutil.copy(os.path.join(r, "Config.xlsx"), os.path.join(r, "Config - Copy.xlsx"))
    xlsx(os.path.join(r, "Config_Final.xlsx"), cfg(150000, "ap.shared@contoso-fin.example"))
    xlsx(os.path.join(r, "CountryMapping.xlsx"), {"Mapping": [["CountryCode", "CountryName", "SAPCompanyCode"],
        ["SG", "Singapore", "1100"], ["MY", "Malaysia", "1200"], ["TH", "Thailand", "1300"]]})
    hdr = ["InvoiceNo", "InvoiceDate", "VendorID", "Country", "Amount", "ApprovalStatus", "Remarks"]
    rows = lambda m: [hdr, [f"INV-{m}-001", f"2026-{m}-03", "V1001", "SG", 1250.5, "Approved", ""],
                      [f"INV-{m}-002", f"2026-{m}-05", "V1002", "MY", 250000, "Approved", ""],
                      [f"INV-{m}-003", f"2026-{m}-07", "", "SG", 300, "Approved", ""],
                      [f"INV-{m}-004", f"2026-{m}-09", "V1004", "TH", 900, "Approved", ""],
                      [f"INV-{m}-005", f"2026-{m}-11", "V1005", "SG", 480, "Pending", ""]]
    xlsx(os.path.join(r, "Input_Oct.xlsx"), {"Invoices": rows("10")})
    xlsx(os.path.join(r, "Input_Nov.xlsx"), {"Invoices": rows("11")})
    out = [hdr + ["Status", "SAPDocNo"]] + [x + y for x, y in zip(rows("10")[1:], [["Posted", "5100004711"],
            ["Skipped", ""], ["Skipped", ""], ["Skipped", ""], ["Skipped", ""]])]
    xlsx(os.path.join(r, "Invoice_Result_202610.xlsx"), {"Result": out})
    old = os.path.join(tmp, "old")
    xlsx(os.path.join(old, "Input_Jan.xlsx"), {"Invoices": [hdr[:6]] + [x[:6] for x in rows("01")[1:]]})
    zipdir(old, os.path.join(r, "Archive 2026 (old).zip"))
    zipdir(os.path.join(tmp, "ref"), os.path.join(base, "Reference%20Files.zip"), encode=True)

    d = Document()
    d.add_heading("Process Design Document - Sales Invoice Processing", 0)
    d.add_paragraph("Version 1.2    Date: 14 June 2023    Author: RPA COE")
    d.add_heading("1. Purpose", 1)
    d.add_paragraph("The robot posts approved vendor sales invoices for Singapore into SAP using transaction FB60, "
                    "so that the Accounts Payable team does not need to key them manually.")
    d.add_heading("2. Scope", 1)
    d.add_paragraph("In scope: invoices for Singapore (SG) only. Out of scope: all other countries.")
    d.add_heading("3. Input", 1)
    d.add_paragraph(r"Monthly Excel file placed by AP in \\fileserver01\finance\SalesInvoices\Incoming, sheet 'Invoices'.")
    d.add_heading("4. Rules", 1)
    for t in ["Only invoices with ApprovalStatus = Approved are processed.",
              "Invoices above 100,000 are skipped and must be posted manually.",
              "Each failed invoice is retried 2 times.",
              "The result file is uploaded to the finance FTP server after each run."]:
        d.add_paragraph(t, style="List Bullet")
    d.add_heading("5. Schedule", 1)
    d.add_paragraph("The robot runs on the 3rd working day of each month at 07:00 SGT.")
    d.add_heading("6. Output", 1)
    d.add_paragraph("Excel result file and an email summary to the AP team.")
    os.makedirs(base, exist_ok=True)
    d.save(os.path.join(base, "Sales%20Invoice%20PDD%20v1.2.docx"))
    shutil.rmtree(tmp)


# ---------------------------------------------------------------- CASE B
def case_b():
    base = os.path.join(OUT, "case_b_compiled_package", "received")
    tmp = os.path.join(OUT, "_tmp_b")
    p = os.path.join(tmp, "pkg")
    for n in ("VendorOnboarding.dll", "VendorOnboarding.Core.dll"):
        os.makedirs(os.path.join(p, "lib", "net6.0-windows7.0"), exist_ok=True)
        open(os.path.join(p, "lib", "net6.0-windows7.0", n), "wb").write(b"MZ\x90\x00" + os.urandom(4096))
    w(os.path.join(p, "content", "project.json"), json.dumps({
        "name": "VendorOnboarding", "description": "", "main": "Main.xaml",
        "dependencies": {"UiPath.System.Activities": "[23.4.2]", "UiPath.UIAutomation.Activities": "[23.4.5]",
                         "UiPath.WebAPI.Activities": "[1.16.2]"},
        "studioVersion": "23.4.0.0", "projectVersion": "2.3.1", "targetFramework": "Windows",
        "expressionLanguage": "CSharp", "designOptions": {"outputType": "Process"},
        "entryPoints": [{"filePath": "Main.xaml"}]}, indent=2))
    w(os.path.join(p, "VendorOnboarding.nuspec"), '<?xml version="1.0"?><package><metadata><id>VendorOnboarding</id>'
      '<version>2.3.1</version><authors>unknown</authors></metadata></package>')
    zipdir(p, os.path.join(base, "VendorOnboarding.2.3.1.nupkg"))
    xlsx(os.path.join(base, "Config.xlsx"), {"Settings": [["Name", "Value"],
        ["PortalUrl", "https://vendors-uat.contoso.example/onboard"], ["ApiEndpoint", "https://api-uat.contoso.example/v2/vendors"],
        ["QueueName", "VendorOnboarding_UAT"], ["MaxRetry", 3], ["NotifyTo", "procurement.ops@contoso.example"]]})
    xlsx(os.path.join(base, "Vendor_Requests_Sample.xlsx"), {"Requests": [["RequestID", "VendorName", "TaxID", "Country", "BankAccount"],
        ["RQ-001", "Acme Pte Ltd", "T1234567A", "SG", "001-234567-8"], ["RQ-002", "Borneo Sdn Bhd", "MY998877", "MY", "5123-4455-66"]]})
    shutil.rmtree(tmp)


# ---------------------------------------------------------------- CASE C
def case_c():
    base = os.path.join(OUT, "case_c_small_no_docs", "received")
    tmp = os.path.join(OUT, "_tmp_c")
    p = os.path.join(tmp, "proj", "Timesheet Reminder")
    w(os.path.join(p, "project.json"), json.dumps({
        "name": "TimesheetReminder", "main": "Start Here.xaml",
        "dependencies": {"UiPath.Excel.Activities": "[2.11.4]", "UiPath.Mail.Activities": "[1.12.3]",
                         "UiPath.System.Activities": "[21.10.4]"},
        "studioVersion": "21.10.5.0", "projectVersion": "1.0.4", "expressionLanguage": "VisualBasic",
        "designOptions": {"outputType": "Process"}}, indent=2))
    w(os.path.join(p, "Start Here.xaml"), xaml("StartHere", [("in_RunMode", "InArgument(x:String)")], f'''
<Flowchart DisplayName="Timesheet Reminder">
  <Flowchart.StartNode><FlowStep><Sequence DisplayName="Run">
    <ui:ReadCsvFile DisplayName="Read settings csv" FilePath="settings.csv" DataTable="[dtSettings]" />
    <ui:ReadRange DisplayName="Read timesheet export" WorkbookPath="C:\\RPA\\Timesheet\\In\\Timesheet_Export.xlsx" SheetName="Export" DataTable="[dtTime]" />
    <ui:FilterDataTable DisplayName="Keep rows with hours below 40" DataTable="[dtTime]" OutputDataTable="[dtMissing]" FilterRowsMode="Keep">
      <ui:FilterDataTable.Filters><scg:List x:TypeArguments="ui:FilterOperationArgument"><ui:FilterOperationArgument Operator="LT" Column="[&quot;HoursLogged&quot;]" Operand="[40]" /><ui:FilterOperationArgument BooleanOperator="And" Operator="NE" Column="[&quot;EmploymentType&quot;]" Operand="[&quot;Contractor&quot;]" /></scg:List></ui:FilterDataTable.Filters>
    </ui:FilterDataTable>
    <ui:InvokeWorkflowFile DisplayName="Run mode specific step" WorkflowFileName="[{Q}Modes\\{Q} + in_RunMode + {Q}.xaml{Q}]" />
    <ui:ForEachRow DisplayName="For each employee missing hours" DataTable="[dtMissing]"><ui:ForEachRow.Body><ActivityAction x:TypeArguments="sd:DataRow"><Sequence DisplayName="Send one reminder">
      <If DisplayName="Is Friday?" Condition="[Now.DayOfWeek = DayOfWeek.Friday]">
        <If.Then><ui:SendOutlookMail DisplayName="Send reminder with manager in CC" To="[row({Q}Email{Q}).ToString]" Cc="[row({Q}ManagerEmail{Q}).ToString]" Subject="Timesheet incomplete - please submit today" Body="[strBody]" /></If.Then>
        <If.Else><ui:SendOutlookMail DisplayName="Send reminder" To="[row({Q}Email{Q}).ToString]" Subject="Timesheet reminder" Body="[strBody]" /></If.Else>
      </If>
    </Sequence></ActivityAction></ui:ForEachRow.Body></ui:ForEachRow>
    <ui:AppendRange DisplayName="Append to reminder log" WorkbookPath="C:\\RPA\\Timesheet\\Log\\ReminderLog.xlsx" SheetName="Log" DataTable="[dtMissing]" />
  </Sequence></FlowStep></Flowchart.StartNode>
</Flowchart>'''))
    w(os.path.join(p, "Modes", "Weekly.xaml"), xaml("Weekly", [], '<Sequence DisplayName="Weekly"><ui:LogMessage DisplayName="Log weekly run" Level="Info" Message="[&quot;Weekly run&quot;]" /></Sequence>'))
    w(os.path.join(p, "Modes", "MonthEnd.xaml"), xaml("MonthEnd", [], f'<Sequence DisplayName="MonthEnd"><ui:SendOutlookMail DisplayName="Send month-end summary to HR" To="hr.payroll@northwind.example" Subject="Month-end timesheet gaps" Body="[strSummary]" /></Sequence>'))
    w(os.path.join(p, "settings.csv"), "Key,Value\nReminderHour,16\nUnusedSetting,abc\n")
    # collision pair + zero-byte file inside the zip
    w(os.path.join(tmp, "proj", "Notes%20Handover.txt"), "Runs from Sue's laptop. Ask Raj for the Friday list.\n")
    w(os.path.join(tmp, "proj", "Notes Handover.txt"), "Runs from the shared VM since March.\n")
    w(os.path.join(tmp, "proj", "empty_template.xlsx"), "")
    xlsx(os.path.join(tmp, "proj", "Timesheet_Export.xlsx"), {"Export": [["EmployeeID", "Name", "Email", "ManagerEmail", "EmploymentType", "HoursLogged", "Week"],
        ["E01", "A. Tan", "a.tan@northwind.example", "m.lee@northwind.example", "Permanent", 32, "2026-W40"],
        ["E02", "B. Ong", "b.ong@northwind.example", "m.lee@northwind.example", "Contractor", 10, "2026-W40"],
        ["E03", "C. Lim", "c.lim@northwind.example", "k.goh@northwind.example", "Permanent", 40, "2026-W40"]]})
    zipdir(os.path.join(tmp, "proj"), os.path.join(base, "Timesheet handover.zip"))
    sec = os.path.join(tmp, "sec")
    w(os.path.join(sec, "credentials.txt"), "not relevant")
    os.makedirs(base, exist_ok=True)
    subprocess.run(["zip", "-q", "-j", "-P", "x9!kq", os.path.join(base, "Passwords_backup.zip"), os.path.join(sec, "credentials.txt")], check=True)
    shutil.rmtree(tmp)


case_a(); case_b(); case_c()
print("fixtures in", OUT)
