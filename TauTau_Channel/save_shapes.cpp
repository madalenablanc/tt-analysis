#include <algorithm>
#include <iostream>
#include <string>
#include <vector>

#include "TFile.h"
#include "TH1.h"
#include "TH1D.h"
#include "TNamed.h"

using namespace std;

namespace {

constexpr double MIN_BACKGROUND_PER_BIN = 0.5;

TH1D* LoadHist(const char* fileName, const char* newName, const char* histName = "MVA_BDT") {
    TFile input(fileName);
    if (input.IsZombie()) {
        cerr << "ERROR: cannot open " << fileName << endl;
        return nullptr;
    }

    auto* policy = dynamic_cast<TNamed*>(input.Get("normalization_policy"));
    if (!policy || string(policy->GetTitle()) != "plot_m_double_arm_v1") {
        cerr << "ERROR: " << fileName
             << " is a legacy or unaudited BDT output. Run python3 apply_bdt.py first." << endl;
        return nullptr;
    }

    TH1* hist = dynamic_cast<TH1*>(input.Get(histName));
    if (!hist) {
        cerr << "ERROR: histogram '" << histName << "' missing in " << fileName << endl;
        return nullptr;
    }

    TH1D* clone = new TH1D(newName, hist->GetTitle(),
                           hist->GetNbinsX(),
                           hist->GetXaxis()->GetXmin(),
                           hist->GetXaxis()->GetXmax());
    clone->SetDirectory(nullptr);
    for (int bin = 0; bin <= hist->GetNbinsX() + 1; ++bin) {
        clone->SetBinContent(bin, hist->GetBinContent(bin));
        clone->SetBinError(bin, hist->GetBinError(bin));
    }

    // Physical event weights are set in apply_bdt.py; preserve their yield.

    return clone;
}

std::vector<double> BuildAdaptiveBdtEdges(const TH1D* backgroundHist) {
    const int nbins = backgroundHist->GetNbinsX();
    const TAxis* axis = backgroundHist->GetXaxis();
    std::vector<double> reversedEdges;
    reversedEdges.reserve(nbins + 1);
    reversedEdges.push_back(axis->GetXmax());

    double accumulatedBackground = 0.0;
    for (int bin = nbins; bin >= 1; --bin) {
        accumulatedBackground += backgroundHist->GetBinContent(bin);
        if (accumulatedBackground >= MIN_BACKGROUND_PER_BIN) {
            reversedEdges.push_back(axis->GetBinLowEdge(bin));
            accumulatedBackground = 0.0;
        }
    }

    if (reversedEdges.back() != axis->GetXmin()) {
        reversedEdges.push_back(axis->GetXmin());
    }

    std::reverse(reversedEdges.begin(), reversedEdges.end());
    reversedEdges.erase(std::unique(reversedEdges.begin(), reversedEdges.end()), reversedEdges.end());
    return reversedEdges;
}

TH1D* RebinWithEdges(TH1D* hist, const char* newName, const std::vector<double>& edges) {
    TH1* rebinned = hist->Rebin(static_cast<int>(edges.size()) - 1, newName, edges.data());
    TH1D* rebinnedHist = dynamic_cast<TH1D*>(rebinned);
    if (!rebinnedHist) {
        cerr << "ERROR: failed to rebin histogram '" << newName << "'" << endl;
        return nullptr;
    }
    rebinnedHist->SetDirectory(nullptr);
    return rebinnedHist;
}

}  // namespace

int main() {
    TH1::AddDirectory(kFALSE);

    TH1D* bdt_data_raw   = LoadHist("TMVApp_dados.root",  "bdt_data_raw");
    TH1D* bdt_qcd_raw    = LoadHist("TMVApp_QCD.root",    "bdt_qcd_raw");
    TH1D* bdt_dy_raw     = LoadHist("TMVApp_DY.root",     "bdt_dy_raw");
    TH1D* bdt_ttjets_raw = LoadHist("TMVApp_ttjets.root", "bdt_ttjets_raw");
    // Signal weights are already normalized upstream; keep the TMVA output yield.
    TH1D* bdt_sinal_raw  = LoadHist("TMVApp_sinal.root",  "bdt_sinal_raw");

    if (!bdt_data_raw || !bdt_qcd_raw || !bdt_dy_raw || !bdt_ttjets_raw || !bdt_sinal_raw) {
        cerr << "ERROR: failed to build one or more TauTau BDT shapes" << endl;
        return 1;
    }

    TH1D* backgroundSum = dynamic_cast<TH1D*>(bdt_dy_raw->Clone("bdt_background_sum"));
    if (!backgroundSum) {
        cerr << "ERROR: failed to clone background sum histogram" << endl;
        return 1;
    }
    backgroundSum->SetDirectory(nullptr);
    backgroundSum->Add(bdt_ttjets_raw);
    backgroundSum->Add(bdt_qcd_raw);

    const std::vector<double> edges = BuildAdaptiveBdtEdges(backgroundSum);
    TH1D* bdt_data   = RebinWithEdges(bdt_data_raw,   "bdt_data",   edges);
    TH1D* bdt_qcd    = RebinWithEdges(bdt_qcd_raw,    "bdt_qcd",    edges);
    TH1D* bdt_dy     = RebinWithEdges(bdt_dy_raw,     "bdt_dy",     edges);
    TH1D* bdt_ttjets = RebinWithEdges(bdt_ttjets_raw, "bdt_ttjets", edges);
    TH1D* bdt_sinal  = RebinWithEdges(bdt_sinal_raw,  "bdt_sinal",  edges);

    if (!bdt_data || !bdt_qcd || !bdt_dy || !bdt_ttjets || !bdt_sinal) {
        cerr << "ERROR: failed to rebin one or more TauTau BDT shapes" << endl;
        return 1;
    }

    cout << "=== TauTau BDT shape yields ===" << endl;
    cout << "BDT bins after rebinning: " << bdt_data->GetNbinsX() << endl;
    cout << "Adaptive rule: merge highest-score bins until each final bin has background >= "
         << MIN_BACKGROUND_PER_BIN << endl;
    cout << "BDT bin edges:";
    for (int bin = 1; bin <= bdt_data->GetNbinsX() + 1; ++bin) {
        cout << " " << bdt_data->GetXaxis()->GetBinLowEdge(bin);
    }
    cout << endl;
    cout << "Data:   " << bdt_data->Integral() << endl;
    cout << "QCD:    " << bdt_qcd->Integral() << endl;
    cout << "DY:     " << bdt_dy->Integral() << endl;
    cout << "ttjets: " << bdt_ttjets->Integral() << endl;
    cout << "Signal: " << bdt_sinal->Integral() << endl;

    TFile output("TauTau_shapes.root", "RECREATE", "");
    if (output.IsZombie()) {
        cerr << "ERROR: cannot create TauTau_shapes.root" << endl;
        return 1;
    }

    output.cd();
    bdt_data->Write();
    bdt_qcd->Write();
    bdt_dy->Write();
    bdt_ttjets->Write();
    bdt_sinal->Write();
    output.Close();

    cout << "Saved TauTau_shapes.root" << endl;
    return 0;
}
