import { Component } from '@angular/core';
import { OnInit } from '@angular/core';
import { ApiService } from 'src/app/services/api.service';
import { FormsModule } from '@angular/forms';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatFormFieldModule } from '@angular/material/form-field';
import { CommonModule } from '@angular/common';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { Dialog } from '@angular/cdk/dialog';

@Component({
  selector: 'app-table',
  templateUrl: './table.component.html',
  styleUrls: ['./table.component.scss'],
  standalone: true,
  imports: [MatFormFieldModule, MatSelectModule, MatInputModule, FormsModule, CommonModule, MatButtonModule, MatIconModule, MatDialogModule],
})
export class TableComponent implements OnInit {
  IsLoaded: boolean = false;
  schema: any = null;
  diagramUrl: string | null = null;
  options: string[] = ['DAC', 'RBAC', 'ABAC', 'HBAC', 'STaRAC', 'PBAC', 'RuBAC'];
  STaRAC_Options = ['Location', 'Time', 'Both'];
  DAC_Options1 = ['Document', 'Repo', 'Both'];
  DAC_Options2 = ['Ownership', 'Acces', 'Both'];
  RBAC_Options = ['Access', 'Operations', 'Both'];
  HBAC_Options = ['Flag','Activity','Both'];
  ABAC_Options = ['User','Document','Both'];
  PBAC_Options = ['Company','Department','Both'];
  RuBAC_Options = ['Permissions','Others','Both'];
  selections: (string | null)[] = Array(6).fill(null);
  availableOptions: string[][] = Array(6).fill(null).map(() => [...this.options]);
  STaRAC: string[] = ['Location']
  DAC_Files: string[] = ['Document']
  DAC_Types: string[] = ['Ownership']
  RBAC: string[] = ['Access']
  HBAC: string[] = ['Flag']
  ABAC: string[] = ['User']
  PBAC: string[] = ['Company']
  RuBAC: string[] = ['Permissions']

  constructor(
    private apiService: ApiService,
    public dialog: MatDialog
  ) { }

  clear() {
    this.options = ['DAC', 'RBAC', 'ABAC', 'HBAC', 'STaRAC', 'PBAC', 'RuBAC'];
    this.selections = Array(7).fill(null);
    this.availableOptions = Array(7).fill(null).map(() => [...this.options]);
    this.diagramUrl = null;
    this.IsLoaded = false;
  }


  onSelectionChange(index: number, value: string) {
    this.selections[index] = value;
    this.updateAvailableOptions(index);
  }

  onSelectionChangeSTaRAC(index: number, value: string) {
    this.STaRAC = [];
    if ( value == 'Both' )
      this.STaRAC = this.STaRAC_Options.slice(0, 2);
    else
      this.STaRAC.push(value);
  }
  onSelectionChangeDAC1(index: number, value: string) {
    this.DAC_Files = [];
    if ( value == 'Both' )
      this.DAC_Files = this.DAC_Options1.slice(0, 2);
    else
    this.DAC_Files.push(value);
  }
  onSelectionChangeDAC2(index: number, value: string) {
    this.DAC_Types = [];
    if ( value == 'Both' )
      this.DAC_Types = this.DAC_Options2.slice(0, 2);
    else
    this.DAC_Types.push(value);
  }
  onSelectionChangeRBAC(index: number, value: string) {
    this.RBAC = [];
    if ( value == 'Both' )
      this.RBAC = this.RBAC_Options.slice(0, 2);
    else
    this.RBAC.push(value);
  }

  onSelectionChangeHBAC(index: number, value: string) {
    this.HBAC = [];
    if ( value == 'Both' )
      this.HBAC = this.HBAC_Options.slice(0, 2);
    else
    this.HBAC.push(value);
  }

  onSelectionChangeABAC(index: number, value: string) {
    this.ABAC = [];
    if ( value == 'Both' )
      this.ABAC = this.ABAC_Options.slice(0, 2);
    else
    this.ABAC.push(value);
  }

  onSelectionChangePBAC(index: number, value: string) {
    this.PBAC = [];
    if ( value == 'Both' )
      this.PBAC = this.PBAC_Options.slice(0, 2);
    else
    this.PBAC.push(value);
  }

  onSelectionChangeRuBAC(index: number, value: string) {
    this.RuBAC = [];
    if ( value == 'Both' )
      this.RuBAC = this.RuBAC_Options.slice(0, 2);
    else
    this.RuBAC.push(value);
  }

  updateAvailableOptions(index: number) {
    const selectedOptions = this.selections.slice(0, index + 1).filter(selection => selection !== null);
    for (let i = index + 1; i < this.availableOptions.length; i++) {
      this.availableOptions[i] = this.options.filter(option => !selectedOptions.includes(option));
      this.selections[i] = null;
    }
  }

  generateDiagram() {
    console.log(this.selections);
    this.DAC_Files = this.DAC_Files.map(element => element.toLowerCase());
    this.DAC_Types = this.DAC_Types.map(element => element.toLowerCase());
    this.RBAC = this.RBAC.map(element => element.toLowerCase());
    this.ABAC = this.ABAC.map(element => element.toLowerCase());
    this.HBAC = this.HBAC.map(element => element.toLowerCase());
    this.STaRAC = this.STaRAC.map(element => element.toLowerCase());
    this.PBAC = this.PBAC.map(element => element.toLowerCase());
    this.RuBAC = this.RuBAC.map(element => element.toLowerCase());

    const filteredArray: string[] = this.selections.filter((element): element is string => element !== null);
    console.log(filteredArray);
    this.apiService.getERDiagram(filteredArray,
      this.DAC_Files,
      this.DAC_Types,
      this.RBAC,
      this.ABAC,
      this.HBAC,
      this.STaRAC,
      this.PBAC,
      this.RuBAC
    ).then((response) => {
    }).catch((error) => {
      console.error(error);
    });


  }

  async ngOnInit() {
  }

  openRBACDialog() {
    const dialogRef = this.dialog.open(rbacDialog);

    dialogRef.afterClosed().subscribe(result => {
      console.log(`Dialog result: ${result}`);
    });
  }

  openDACDialog() {
    const dialogRef = this.dialog.open(dacDialog);

    dialogRef.afterClosed().subscribe(result => {
      console.log(`Dialog result: ${result}`);
    });
  }

  openSTARACDialog() {
    const dialogRef = this.dialog.open(staracDialog);

    dialogRef.afterClosed().subscribe(result => {
      console.log(`Dialog result: ${result}`);
    });
  }

  openHBACDialog() {
    const dialogRef = this.dialog.open(hbacDialog);

    dialogRef.afterClosed().subscribe(result => {
      console.log(`Dialog result: ${result}`);
    });
  }

  openABACDialog() {
    const dialogRef = this.dialog.open(abacDialog);

    dialogRef.afterClosed().subscribe(result => {
      console.log(`Dialog result: ${result}`);
    });
  }

  openPBACDialog() {
    const dialogRef = this.dialog.open(pbacDialog);

    dialogRef.afterClosed().subscribe(result => {
      console.log(`Dialog result: ${result}`);
    });
  }

  openRuBACDialog() {
    const dialogRef = this.dialog.open(rubacDialog);

    dialogRef.afterClosed().subscribe(result => {
      console.log(`Dialog result: ${result}`);
    });
  }

}


@Component({
  selector: 'pbac-dialog',
  templateUrl: 'PBAC.html',
  standalone: true,
  imports: [MatDialogModule, MatButtonModule],
})
export class pbacDialog {}

@Component({
  selector: 'rbac-dialog',
  templateUrl: 'RBAC.html',
  standalone: true,
  imports: [MatDialogModule, MatButtonModule],
})
export class rbacDialog {}

@Component({
  selector: 'mac-dialog',
  templateUrl: 'DAC.html',
  standalone: true,
  imports: [MatDialogModule, MatButtonModule],
})
export class dacDialog {}

@Component({
  selector: 'starac-dialog',
  templateUrl: 'STARAC.html',
  standalone: true,
  imports: [MatDialogModule, MatButtonModule],
})
export class staracDialog {}

@Component({
  selector: 'hbac-dialog',
  templateUrl: 'HBAC.html',
  standalone: true,
  imports: [MatDialogModule, MatButtonModule],
})
export class hbacDialog {}

@Component({
  selector: 'abac-dialog',
  templateUrl: 'ABAC.html',
  standalone: true,
  imports: [MatDialogModule, MatButtonModule],
})
export class abacDialog {}

@Component({
  selector: 'rubac-dialog',
  templateUrl: 'RUBAC.html',
  standalone: true,
  imports: [MatDialogModule, MatButtonModule],
})
export class rubacDialog {}