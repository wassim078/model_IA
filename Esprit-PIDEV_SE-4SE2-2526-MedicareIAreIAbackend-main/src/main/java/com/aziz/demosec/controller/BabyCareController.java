package com.aziz.demosec.controller;

import com.aziz.demosec.Entities.*;
import com.aziz.demosec.dto.baby.*;
import com.aziz.demosec.repository.PatientRepository;
import com.aziz.demosec.service.BabyCareService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

import jakarta.validation.Valid;

import java.time.LocalDate;
import java.util.List;

@RestController
@RequestMapping("/api/baby-care")
@RequiredArgsConstructor
@CrossOrigin(origins = "*")
public class BabyCareController {
    private final BabyCareService babyService;
    private final PatientRepository patientRepository;

    @PostMapping("/profile")
    public ResponseEntity<BabyProfileResponseDTO> createProfile(@RequestParam String parentId, @Valid @RequestBody BabyProfileRequestDTO dto, Authentication authentication) {
        Long resolvedPatientId = resolvePatientId(parentId, authentication);
        if (resolvedPatientId == null) return ResponseEntity.badRequest().build();
        return ResponseEntity.status(HttpStatus.CREATED).body(babyService.createProfile(resolvedPatientId, dto));
    }

    @GetMapping("/profile/{patientId}")
    public ResponseEntity<BabyProfileResponseDTO> getProfileByPatientId(@PathVariable String patientId, Authentication authentication) {
        Long resolvedPatientId = resolvePatientId(patientId, authentication);
        if (resolvedPatientId == null) return ResponseEntity.badRequest().build();

        BabyProfileResponseDTO profile = babyService.getProfileByPatientId(resolvedPatientId);
        if (profile == null) return ResponseEntity.notFound().build();
        return ResponseEntity.ok(profile);
    }

    @GetMapping("/profiles/{patientId}")
    public ResponseEntity<List<BabyProfileResponseDTO>> getProfilesByPatientId(@PathVariable String patientId, Authentication authentication) {
        Long resolvedPatientId = resolvePatientId(patientId, authentication);
        if (resolvedPatientId == null) return ResponseEntity.badRequest().build();

        List<BabyProfileResponseDTO> profiles = babyService.getProfilesByPatientId(resolvedPatientId);
        if (profiles.isEmpty()) return ResponseEntity.notFound().build();
        return ResponseEntity.ok(profiles);
    }

    private Long resolvePatientId(String rawPatientId, Authentication authentication) {
        // Always prefer the authenticated identity so frontend ID mismatches cannot fetch wrong patient data.
        if (authentication != null && authentication.getName() != null) {
            Long authPatientId = patientRepository.findByEmail(authentication.getName())
                    .map(Patient::getId)
                    .orElse(null);
            if (authPatientId != null) return authPatientId;
        }

        try {
            Long parsedId = Long.valueOf(rawPatientId);
            if (parsedId > 0) return parsedId;
        } catch (Exception ignored) {
            // Fallback to authenticated user when frontend sends "undefined"/"null"/"me".
        }
        return null;
    }

    @GetMapping("/dashboard/{babyId}")
    public ResponseEntity<BabyDashboardDTO> getDashboard(@PathVariable Long babyId) {
        return ResponseEntity.ok(babyService.getDashboard(babyId));
    }

    @GetMapping("/vaccines/{babyId}")
    public ResponseEntity<VaccinationOverviewDTO> getVaccines(@PathVariable Long babyId) {
        return ResponseEntity.ok(babyService.getVaccinationOverview(babyId));
    }

    @GetMapping("/journal/{babyId}")
    public ResponseEntity<List<JournalEntryResponseDTO>> getJournal(@PathVariable Long babyId) {
        return ResponseEntity.ok(babyService.getJournal(babyId));
    }

    @PostMapping("/journal/{babyId}")
    public ResponseEntity<JournalEntryResponseDTO> addJournalEntry(
            @PathVariable Long babyId,
            @Valid @RequestBody JournalEntryRequestDTO dto) {
        return ResponseEntity.ok(babyService.addJournalEntry(babyId, dto.getType(), dto.getValue(), dto.getNotes(), dto.getMetadata()));
    }

    @DeleteMapping("/journal/{id}")
    public ResponseEntity<Void> deleteJournalEntry(@PathVariable Long id) {
        babyService.deleteJournalEntry(id);
        return ResponseEntity.ok().build();
    }

    @PostMapping("/vaccines/{babyId}/administered")
    public ResponseEntity<VaccineSummaryDTO> addVaccineRecord(
            @PathVariable Long babyId,
            @RequestParam String name,
            @RequestParam @org.springframework.format.annotation.DateTimeFormat(iso = org.springframework.format.annotation.DateTimeFormat.ISO.DATE) LocalDate date) {
        return ResponseEntity.ok(babyService.addVaccineRecord(babyId, name, date));
    }

    @DeleteMapping("/vaccines/{babyId}/reset")
    public ResponseEntity<Void> resetVaccineRecord(
            @PathVariable Long babyId,
            @RequestParam String name) {
        babyService.deleteVaccineRecord(babyId, name);
        return ResponseEntity.ok().build();
    }

    // DIAPER ENDPOINTS
    @GetMapping("/diapers/{babyId}")
    public ResponseEntity<List<DiaperRecordDTO>> getDiapers(@PathVariable Long babyId) {
        return ResponseEntity.ok(babyService.getDiapers(babyId));
    }

    @PostMapping("/diapers/{babyId}")
    public ResponseEntity<DiaperRecordDTO> addDiaper(@PathVariable Long babyId, @Valid @RequestBody DiaperRecordDTO dto) {
        return ResponseEntity.ok(babyService.addDiaper(babyId, dto));
    }

    @PutMapping("/diapers/record/{id}")
    public ResponseEntity<DiaperRecordDTO> updateDiaper(@PathVariable Long id, @Valid @RequestBody DiaperRecordDTO dto) {
        return ResponseEntity.ok(babyService.updateDiaper(id, dto));
    }

    @DeleteMapping("/diapers/record/{id}")
    public ResponseEntity<Void> deleteDiaper(@PathVariable Long id) {
        babyService.deleteDiaper(id);
        return ResponseEntity.ok().build();
    }
}
