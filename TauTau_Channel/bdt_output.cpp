#include <TFile.h>
#include <TH1.h>
#include <TCanvas.h>
#include <TLegend.h>
#include <TROOT.h>
#include <TStyle.h>
#include <TColor.h>
#include <THStack.h>
#include <TApplication.h>
#include <TAxis.h>
#include <TNamed.h>
#include <iostream>
#include <string>

int main() { // plots bdt output

    TApplication app("app",NULL,NULL);

    // Abrir os arquivos contendo os histogramas
    TFile *fileDY = TFile::Open("TMVApp_DY.root");
    TFile *fileQCD = TFile::Open("TMVApp_QCD.root");
    TFile *fileTTJets = TFile::Open("TMVApp_ttjets.root");
    TFile *fileSinal = TFile::Open("TMVApp_sinal.root");
    TFile *fileDados = TFile::Open("TMVApp_dados.root");

    gROOT->SetBatch(kTRUE);
    for (TFile* file : {fileDY, fileQCD, fileTTJets, fileSinal, fileDados}) {
        auto* policy = file && !file->IsZombie()
            ? dynamic_cast<TNamed*>(file->Get("normalization_policy")) : nullptr;
        if (!policy || std::string(policy->GetTitle()) != "plot_m_double_arm_v1" ||
            !dynamic_cast<TH1D*>(file->Get("MVA_BDT"))) {
            std::cerr << "Run python3 apply_bdt.py before plotting BDT outputs." << std::endl;
            return 1;
        }
    }

    // Extrair os histogramas dos arquivos
    TH1D *histDY = (TH1D*)fileDY->Get("MVA_BDT");
    TH1D *histQCD = (TH1D*)fileQCD->Get("MVA_BDT");
    TH1D *histTTJets = (TH1D*)fileTTJets->Get("MVA_BDT");
    TH1D *histSinal = (TH1D*)fileSinal->Get("MVA_BDT");
    TH1D *histDados = (TH1D*)fileDados->Get("MVA_BDT");

    TH1D sum_bkg;

    histDY->Rebin(4); // Reagrupa em 20 bins (80/4 = 20)
    histQCD->Rebin(4);
    histTTJets->Rebin(4);
    histSinal->Rebin(4);
    histDados->Rebin(4);

    // Backgrounds already carry the physical weights used by plot_m.py.
    histSinal->Scale(1000.0); // Display only.

    sum_bkg=*histDY;
    sum_bkg.Add(histQCD);
    sum_bkg.Add(histTTJets);
    sum_bkg.SetFillColor(kGray+1);
    sum_bkg.SetFillStyle(3354);

    // Criar um TCanvas para desenhar o histograma
    TCanvas *canvas = new TCanvas("canvas", "Stacked Histogram", 800, 600);

    // Criar um TStack para sobrepor os histogramas
    THStack *stack = new THStack("stack", "Stacked Histogram");

    // Definir cores para os histogramas
    histDY->SetFillColor(kYellow);
    histQCD->SetFillColor(kRed);
    histTTJets->SetFillColor(kGreen);
    histDY->SetLineColor(kYellow);
    histQCD->SetLineColor(kRed);
    histTTJets->SetLineColor(kGreen);
    histSinal->SetLineColor(kBlack);
    histSinal->SetLineWidth(3);
    histDados->SetLineColor(kBlack);
    histDados->SetLineWidth(2);

    //histSinal->Scale(100);

    // Adicionar os histogramas ao TStack
    stack->Add(histDY);
    stack->Add(histQCD);
    stack->Add(histTTJets);

    // Desenhar o TStack
    stack->SetMinimum(0.01);   // For log scale, must be > 0
    stack->SetMaximum(10000);

    canvas->SetLogy();

    stack->Draw("histo"); // "nostack" para sobrepor
    histSinal->Draw("histo && same");
    histDados->Draw("e && same");
    sum_bkg.Draw("same && E2");

    // Criar a legenda
    TLegend *legend = new TLegend(0.7, 0.7, 0.9, 0.9);
    legend->AddEntry(histQCD, "QCD contribution", "f");
    legend->AddEntry(histDY, "DY contribution", "f");
    legend->AddEntry(histTTJets, "TTJets contribution", "f");
    legend->AddEntry(histSinal, "Signal (x1000)", "l");
    legend->AddEntry(histDados, "Data", "l");
    legend->SetBorderSize(1);
    legend->SetFillColor(0);
    legend->Draw();
    stack->GetXaxis()->SetTitle("BDT output");
    stack->GetYaxis()->SetTitle("Events");

    // Mostrar o canvas
    canvas->Draw();
    canvas->SaveAs("bdt_output.png");

    bool interactive = false;

        if (interactive) {
        app.Run(true);
        }


}

