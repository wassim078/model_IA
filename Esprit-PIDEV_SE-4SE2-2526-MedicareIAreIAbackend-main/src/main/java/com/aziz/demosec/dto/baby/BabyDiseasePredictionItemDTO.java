package com.aziz.demosec.dto.baby;

import lombok.Builder;
import lombok.Data;

import java.util.List;

@Data
@Builder
public class BabyDiseasePredictionItemDTO {
    private String disease;
    private double score;
    private List<String> matchedSymptoms;
    private List<String> matchedRiskFactors;
    private List<String> precautions;
    private List<String> medicines;
}

