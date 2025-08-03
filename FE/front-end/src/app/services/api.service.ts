import { Injectable } from '@angular/core';
import axios from 'axios';
import { saveAs } from 'file-saver';

@Injectable({
  providedIn: 'root'
})
export class ApiService {

  constructor() { }

  async getERDiagram(options: string[],
    DAC_Files: string[],
    DAC_Types: string[],
    RBAC: string[],
    ABAC: string[],
    HBAC: string[],
    STaRAC: string[],
    PBAC: string[],
    RuBAC: string[]) {
    const response = await axios.post('http://localhost:5000/er-diagram', {
      options, DAC_Files, DAC_Types, RBAC, ABAC, HBAC, STaRAC, PBAC, RuBAC,
    }, {
      responseType: 'blob'
    });
    const filename = response.headers['content-disposition'] ?
      response.headers['content-disposition'].split('filename=')[1] : 'generated_diagram.png';

    saveAs(response.data, filename);
  }

}