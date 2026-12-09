(event `Hint`
  (if (`self.LidUp`)
    (if (`self.Ended`)
      _
      (elif (`self.StarUp`)
        (if (== (`self.ViewTag`) "Cam.Orrery")
          (`self.ShowCaption` "The star stands free of the sun. Take it." 7.0)
          (else
            (`self.ShowCaption` "The star has risen out of the sun. Lean in to it: click the orrery, or press O." 7.0)))
        (elif (`self.OrreryDone`)
          (`self.ShowCaption` "Watch the sun." 4.0)
          (elif (!= (`self.ViewTag`) "Cam.Orrery")
            (`self.ShowCaption` "Three small worlds have risen under the lid. Lean in to them: click the orrery, or press O." 8.0)
            (elif (`self.GlassOn`)
              (`self.ShowCaption` "Push each world round until it stands inside its own ghost: the red world over the star, the ringed world over the ringed sign, the pale world over the crescent." 11.0)
              (elif (`self.GhostSaid`)
                (`self.ShowCaption` "The glass shows where each world stood that winter. Raise it again (press L), and push each world into its ghost." 9.0)
                (else
                  (`self.ShowCaption` "Each world can be pushed around the sun. The glass shows where each stood that winter: raise it (click it, or press L) and look at the orrery through it." 11.0))))))))
    (elif (`self.PinsDown`)
      (if (`self.SignsDrawerSeen`)
        (if (and (== (`self.ViewTag`) "Cam.SignsDrawer") (not (and (or (`self.HasGreat`) (`self.PlacedGreat`)) (or (`self.HasCrank`) (`self.CrankOn`)))))
          (`self.ShowCaption` "Take what the drawer holds: click the crank, and the great wheel." 7.0)
          (elif (`self.MazeDone`)
            (if (== (`self.ViewTag`) "Cam.Back")
              (if (== (`self.InHand`) "Crank")
                (`self.ShowCaption` "Offer the crank to the first wheel: click the square boss at its centre." 7.0)
                (elif (and (`self.CrankOn`) (`self.TrainWhole`))
                  (`self.ShowCaption` "Wind the crank: drag it round and round, clockwise." 7.0)
                  (elif (and (`self.TrainWhole`) (`self.HasCrank`))
                    (`self.ShowCaption` "The train is whole, and too stiff for a finger. The first wheel ends in a square boss, and the crank fits it: click the crank in your inventory, then the boss." 10.0)
                    (elif (`self.TrainWhole`)
                      (`self.ShowCaption` "The train is whole, and too stiff for a finger. It wants the crank that lies in the drawer under the three dials, on the left side of the casket (or press 9)." 9.0)
                      (elif (!= (`self.InHand`) "None")
                        (`self.ShowCaption` "Offer the wheel to a bare spindle: click the spindle. Each wheel fits one place only." 8.0)
                        (elif (or (`self.HasWheel`) (`self.HasGreat`))
                          (`self.ShowCaption` "Two spindles stand bare. Click a wheel in your inventory to take it in hand, then click the spindle it belongs on." 9.0)
                          (else
                            (`self.ShowCaption` "A train of wheels, with a place still empty. A great wheel lies in the drawer under the three dials, on the left side of the casket (or press 9)." 9.0))))))))
              (else
                (`self.ShowCaption` "Two doors have sprung open on the back of the casket. Step back, walk round and click its back (or press 0)." 7.0)))
            (elif (== (`self.ViewTag`) "Cam.Maze")
              (`self.ShowCaption` "Drag across the glass to tip the tray. Every ring has a gap: walk the ball inward, ring by ring, to the hole at the centre." 9.0)
              (else
                (`self.ShowCaption` "The lid holds a steel ball in a ring maze. Lean over it: click the glass, or press M." 8.0)))))
        (else
          (`self.ShowCaption` "The drawer under the three dials is free. Draw it out: a crank and a great wheel lie inside." 8.0)))
      (elif (`self.DoorOpen`)
        (if (and (`self.HasGlass`) (or (`self.HasWheel`) (`self.PlacedSmall`)))
          (if (`self.SignsSeen`)
            (if (== (`self.ViewTag`) "Cam.Signs")
              (`self.ShowCaption` "Set the dials left to right: comet, crescent moon, ringed world, each under its pointer." 8.0)
              (else
                (`self.ShowCaption` "A comet, a moon, a ringed world, in that order. The left side of the casket has three dials: step back, walk round and click it (or press 8)." 9.0)))
            (elif (`self.GlassOn`)
              (`self.ShowCaption` "Carry the glass over the letter. Click the letter to lean in (or press 7), and look where the page is bare." 8.0)
              (else
                (`self.ShowCaption` "The letter promised more, for the glass alone. Raise the glass (click it, or press L) and read the letter again: click it, or press 7." 9.0))))
          (else
            (`self.ShowCaption` "The little cupboard stands open. Take what it holds." 7.0)))
        (elif (`self.KeyInLock`)
          (`self.ShowCaption` "The key stands in the lock. Turn it by hand, a quarter turn clockwise." 7.0)
          (elif (`self.HasKey`)
            (if (== (`self.ViewTag`) "Cam.Lock")
              (`self.ShowCaption` "A small brass tear hangs over the keyhole. Swing it all the way aside, then click the keyhole." 8.0)
              (else
                (`self.ShowCaption` "A key wants a lock. Try another side of the casket: step back (scroll out) and click its right-hand side, or press 6." 7.0)))
            (elif (`self.HasMedallion`)
              (if (`self.Inspecting`)
                (`self.ShowCaption` "Its upper leaf turns against the lower. Drag it a quarter turn, clockwise." 7.0)
                (else
                  (`self.ShowCaption` "The medallion deserves a closer look. Click it in your inventory." 6.0)))
              (elif (`self.Solved`)
                (`self.ShowCaption` "The drawer under the front face is loose. Draw it out and take what lies inside." 7.0)
                (else
                  (`self.ShowCaption` "Bring the sixth hour beneath the mark, and set the jewel upon it." 8.0))))))))))

(event `self.ReceiveTick`
  (params (DeltaSeconds :type "Float (single-precision)"))
  (bind (_locationx _locationy _returnvalue) (`self.GetMousePosition`))
  (bind _returnvalue_2 (* (+ (+ 0.3 (* 0.7 (`self.SlotAlpha`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.SlotAlpha`) 3.14159)))) (+ 1.0 (* 0.1 (`self.SlotHotA`)))))
  (if (`KismetSystemLibrary.IsValid` (`self.CaptionWidget`))
    (set `self.CaptionAlpha` (`KismetMathLibrary.FInterpTo` (`self.CaptionAlpha`) (select `bool` (< (`GameplayStatics.GetTimeSeconds`) (`self.CaptionUntil`)) :`true` 1.0) DeltaSeconds 2.5))
    (`Widget.SetRenderOpacity` (`self.CaptionWidget`) (`self.CaptionAlpha`))
    (set `self.CapLift` (`KismetMathLibrary.FInterpTo` (`self.CapLift`) (select `bool` (`self.Inspecting`) :`true` 96.0) DeltaSeconds 6.0))
    (`Widget.SetRenderTranslation` (`self.CaptionWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (* (`self.CapLift`) -1.0))))
  (if (`KismetSystemLibrary.IsValid` (`self.InventoryWidget`))
    (set `self.SlotAlpha` (`KismetMathLibrary.FInterpTo` (`self.SlotAlpha`) (select `bool` (`self.HasMedallion`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.SlotHotA` (`KismetMathLibrary.FInterpTo` (`self.SlotHotA`) (`self.SlotHot`) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.InventoryWidget`) (`self.SlotAlpha`))
    (`Widget.SetRenderScale` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.InventoryWidget`)) (`KismetMathLibrary.MakeVector2D` _returnvalue_2 _returnvalue_2)))
  (bind _over (`self.OverItem` "Glass"))
  (bind _over_2 (`self.OverItem` "Wheel"))
  (bind _over_3 (`self.OverItem` "Great"))
  (bind _over_4 (`self.OverItem` "Crank"))
  (set `self.GlassHot` (select `bool` (and (`self.HasGlass`) _over) :`true` 1.0))
  (set `self.WheelHot` (select `bool` (and (`self.HasWheel`) _over_2) :`true` 1.0))
  (set `self.GreatHot` (select `bool` (and (`self.HasGreat`) _over_3) :`true` 1.0))
  (set `self.CrankHot` (select `bool` (and (`self.HasCrank`) _over_4) :`true` 1.0))
  (if (or (> (`self.GlassHot`) 0.5) (> (`self.WheelHot`) 0.5) (> (`self.GreatHot`) 0.5) (> (`self.CrankHot`) 0.5) (> (`self.HintHot`) 0.5) (> (`self.BackHot`) 0.5))
    (if (not (`self.ItemHover`))
      (set `self.ItemHover` true)
      (set `self.CurrentMouseCursor` "Hand"))
    (elif (`self.ItemHover`)
      (set `self.ItemHover` false)
      (set `self.CurrentMouseCursor` "Default")))
  (if (`KismetSystemLibrary.IsValid` (`self.GlassWidget`))
    (bind _y (`self.SlotOffset` "Glass"))
    (set `self.GlassA` (`KismetMathLibrary.FInterpTo` (`self.GlassA`) (select `bool` (`self.HasGlass`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.GlassY` (`KismetMathLibrary.FInterpTo` (`self.GlassY`) _y DeltaSeconds 7.0))
    (set `self.GlassHotA` (`KismetMathLibrary.FInterpTo` (`self.GlassHotA`) (select `bool` (or (> (`self.GlassHot`) 0.5) (`self.GlassOn`)) :`true` 1.0) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.GlassWidget`) (`self.GlassA`))
    (`Widget.SetRenderTranslation` (`self.GlassWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (`self.GlassY`)))
    (`Widget.SetRenderScale` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.GlassWidget`)) (`KismetMathLibrary.MakeVector2D` (* (+ (+ 0.3 (* 0.7 (`self.GlassA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.GlassA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.GlassHotA`)))) (* (+ (+ 0.3 (* 0.7 (`self.GlassA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.GlassA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.GlassHotA`)))))))
  (if (`KismetSystemLibrary.IsValid` (`self.WheelWidget`))
    (bind _y_2 (`self.SlotOffset` "Wheel"))
    (set `self.WheelA` (`KismetMathLibrary.FInterpTo` (`self.WheelA`) (select `bool` (`self.HasWheel`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.WheelY` (`KismetMathLibrary.FInterpTo` (`self.WheelY`) _y_2 DeltaSeconds 7.0))
    (set `self.WheelHotA` (`KismetMathLibrary.FInterpTo` (`self.WheelHotA`) (select `bool` (or (> (`self.WheelHot`) 0.5) (== (`self.InHand`) "Wheel")) :`true` 1.0) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.WheelWidget`) (`self.WheelA`))
    (`Widget.SetRenderTranslation` (`self.WheelWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (`self.WheelY`)))
    (`Widget.SetRenderScale` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.WheelWidget`)) (`KismetMathLibrary.MakeVector2D` (* (+ (+ 0.3 (* 0.7 (`self.WheelA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.WheelA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.WheelHotA`)))) (* (+ (+ 0.3 (* 0.7 (`self.WheelA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.WheelA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.WheelHotA`)))))))
  (if (`KismetSystemLibrary.IsValid` (`self.GreatWidget`))
    (bind _y_3 (`self.SlotOffset` "Great"))
    (set `self.GreatA` (`KismetMathLibrary.FInterpTo` (`self.GreatA`) (select `bool` (`self.HasGreat`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.GreatY` (`KismetMathLibrary.FInterpTo` (`self.GreatY`) _y_3 DeltaSeconds 7.0))
    (set `self.GreatHotA` (`KismetMathLibrary.FInterpTo` (`self.GreatHotA`) (select `bool` (or (> (`self.GreatHot`) 0.5) (== (`self.InHand`) "Great")) :`true` 1.0) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.GreatWidget`) (`self.GreatA`))
    (`Widget.SetRenderTranslation` (`self.GreatWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (`self.GreatY`)))
    (`Widget.SetRenderScale` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.GreatWidget`)) (`KismetMathLibrary.MakeVector2D` (* (+ (+ 0.3 (* 0.7 (`self.GreatA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.GreatA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.GreatHotA`)))) (* (+ (+ 0.3 (* 0.7 (`self.GreatA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.GreatA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.GreatHotA`)))))))
  (if (`KismetSystemLibrary.IsValid` (`self.CrankWidget`))
    (bind _y_4 (`self.SlotOffset` "Crank"))
    (set `self.CrankA` (`KismetMathLibrary.FInterpTo` (`self.CrankA`) (select `bool` (`self.HasCrank`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.CrankY` (`KismetMathLibrary.FInterpTo` (`self.CrankY`) _y_4 DeltaSeconds 7.0))
    (set `self.CrankHotA` (`KismetMathLibrary.FInterpTo` (`self.CrankHotA`) (select `bool` (or (> (`self.CrankHot`) 0.5) (== (`self.InHand`) "Crank")) :`true` 1.0) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.CrankWidget`) (`self.CrankA`))
    (`Widget.SetRenderTranslation` (`self.CrankWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (`self.CrankY`)))
    (`Widget.SetRenderScale` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.CrankWidget`)) (`KismetMathLibrary.MakeVector2D` (* (+ (+ 0.3 (* 0.7 (`self.CrankA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.CrankA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.CrankHotA`)))) (* (+ (+ 0.3 (* 0.7 (`self.CrankA`))) (* 0.22 (`KismetMathLibrary.Sin` (* (`self.CrankA`) 3.14159)))) (+ 1.0 (* 0.1 (`self.CrankHotA`)))))))
  (if (`self.Orbiting`)
    (if _returnvalue
      (set `self.Orbit` (+ (`self.Orbit0`) (* (- _locationx (`self.PressX`)) (/ 240.0 (`KismetMathLibrary.Conv_IntToDouble` (`self.GetViewportSize`))))))))
  (set `self.OrbitShown` (`KismetMathLibrary.FInterpTo` (`self.OrbitShown`) (`self.Orbit`) DeltaSeconds 14.0))
  (if (> (`KismetMathLibrary.Abs` (- (`self.OrbitShown`) (`self.OrbitDone`))) 0.002)
    (set `self.OrbitDone` (`self.OrbitShown`))
    (`self.PoseWide`))
  (bind _over_5 (`self.OverButton` false))
  (bind _over_6 (`self.OverButton` true))
  (set `self.HintOn` (and (not (`self.Ended`)) (not (`self.Reading`))))
  (set `self.BackOn` (and (!= (`self.ViewTag`) "Cam.Hero") (!= (`self.ViewTag`) "Cam.Open") (not (`self.Inspecting`)) (not (`self.Ended`)) (not (`self.Reading`)) (>= (`GameplayStatics.GetTimeSeconds`) (`self.ViewLock`))))
  (set `self.HintHot` (select `bool` (and (`self.HintOn`) _over_5) :`true` 1.0))
  (set `self.BackHot` (select `bool` (and (`self.BackOn`) _over_6) :`true` 1.0))
  (if (`KismetSystemLibrary.IsValid` (`self.HintWidget`))
    (set `self.HintA` (`KismetMathLibrary.FInterpTo` (`self.HintA`) (* (select `bool` (`self.HintOn`) :`true` 1.0) (+ 0.72 (* 0.28 (`self.HintHot`)))) DeltaSeconds 8.0))
    (`Widget.SetRenderOpacity` (`self.HintWidget`) (`self.HintA`)))
  (if (`KismetSystemLibrary.IsValid` (`self.BackWidget`))
    (set `self.BackA` (`KismetMathLibrary.FInterpTo` (`self.BackA`) (* (select `bool` (`self.BackOn`) :`true` 1.0) (+ 0.72 (* 0.28 (`self.BackHot`)))) DeltaSeconds 8.0))
    (`Widget.SetRenderOpacity` (`self.BackWidget`) (`self.BackA`))
    (`Widget.SetRenderTranslation` (`self.BackWidget`) (`KismetMathLibrary.MakeVector2D` (- 82.0 (/ (`KismetMathLibrary.Conv_IntToDouble` (`self.GetViewportSize`)) (`WidgetLayoutLibrary.GetViewportScale`))))))
  (if (`KismetSystemLibrary.IsValid` (`self.NoteWidget`))
    (set `self.NoteA` (`KismetMathLibrary.FInterpTo` (`self.NoteA`) (select `bool` (`self.Reading`) :`true` 1.0) DeltaSeconds 9.0))
    (`Widget.SetRenderOpacity` (`self.NoteWidget`) (`self.NoteA`))))

(event `self.ReceiveBeginPlay`
  (set `self.bShowMouseCursor` true)
  (bind _returnvalue (`|CreateWidget` "/Game/Vesper/UI/WBP_Caption.WBP_Caption_C" self))
  (set `self.CaptionWidget` _returnvalue)
  (`UserWidget.AddToViewport` _returnvalue 0)
  (`Widget.SetRenderOpacity` _returnvalue 0.0)
  (bind _returnvalue_2 (`|CreateWidget` "/Game/Vesper/UI/WBP_Inventory.WBP_Inventory_C" self))
  (set `self.InventoryWidget` _returnvalue_2)
  (`UserWidget.AddToViewport` _returnvalue_2 1)
  (`Widget.SetRenderOpacity` _returnvalue_2 0.0)
  (`Widget.SetVisibility` _returnvalue_2 "Collapsed")
  (bind _returnvalue_3 (`|CreateWidget` "/Game/Vesper/UI/WBP_Inventory.WBP_Inventory_C" self))
  (set `self.GlassWidget` _returnvalue_3)
  (`UserWidget.AddToViewport` _returnvalue_3 1)
  (`Widget.SetRenderOpacity` _returnvalue_3 0.0)
  (`Widget.SetVisibility` _returnvalue_3 "Collapsed")
  (`Image.SetBrushFromTexture` (`/Game/Vesper/UI/WBP_Inventory.ItemIcon` _returnvalue_3) (`self.GlassIcon`) false)
  (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_Inventory.ItemName` _returnvalue_3) "VESPER GLASS")
  (bind _returnvalue_4 (`|CreateWidget` "/Game/Vesper/UI/WBP_Inventory.WBP_Inventory_C" self))
  (set `self.WheelWidget` _returnvalue_4)
  (`UserWidget.AddToViewport` _returnvalue_4 1)
  (`Widget.SetRenderOpacity` _returnvalue_4 0.0)
  (`Widget.SetVisibility` _returnvalue_4 "Collapsed")
  (`Image.SetBrushFromTexture` (`/Game/Vesper/UI/WBP_Inventory.ItemIcon` _returnvalue_4) (`self.WheelIcon`) false)
  (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_Inventory.ItemName` _returnvalue_4) "SMALL WHEEL")
  (bind _returnvalue_5 (`|CreateWidget` "/Game/Vesper/UI/WBP_Inventory.WBP_Inventory_C" self))
  (set `self.GreatWidget` _returnvalue_5)
  (`UserWidget.AddToViewport` _returnvalue_5 1)
  (`Widget.SetRenderOpacity` _returnvalue_5 0.0)
  (`Widget.SetVisibility` _returnvalue_5 "Collapsed")
  (`Image.SetBrushFromTexture` (`/Game/Vesper/UI/WBP_Inventory.ItemIcon` _returnvalue_5) (`self.GreatIcon`) false)
  (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_Inventory.ItemName` _returnvalue_5) "GREAT WHEEL")
  (bind _returnvalue_6 (`|CreateWidget` "/Game/Vesper/UI/WBP_Inventory.WBP_Inventory_C" self))
  (set `self.CrankWidget` _returnvalue_6)
  (`UserWidget.AddToViewport` _returnvalue_6 1)
  (`Widget.SetRenderOpacity` _returnvalue_6 0.0)
  (`Widget.SetVisibility` _returnvalue_6 "Collapsed")
  (`Image.SetBrushFromTexture` (`/Game/Vesper/UI/WBP_Inventory.ItemIcon` _returnvalue_6) (`self.CrankIcon`) false)
  (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_Inventory.ItemName` _returnvalue_6) "WINDING CRANK")
  (bind _returnvalue_7 (`|CreateWidget` "/Game/Vesper/UI/WBP_Note.WBP_Note_C" self))
  (set `self.NoteWidget` _returnvalue_7)
  (`UserWidget.AddToViewport` _returnvalue_7 40)
  (`Widget.SetRenderOpacity` _returnvalue_7 0.0)
  (`Widget.SetVisibility` _returnvalue_7 "HitTestInvisible")
  (bind _returnvalue_8 (`|CreateWidget` "/Game/Vesper/UI/WBP_HudButton.WBP_HudButton_C" self))
  (set `self.HintWidget` _returnvalue_8)
  (`UserWidget.AddToViewport` _returnvalue_8 2)
  (`Widget.SetRenderOpacity` _returnvalue_8 0.0)
  (`Widget.SetVisibility` _returnvalue_8 "HitTestInvisible")
  (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_HudButton.Glyph` _returnvalue_8) "?")
  (bind _returnvalue_9 (`|CreateWidget` "/Game/Vesper/UI/WBP_HudButton.WBP_HudButton_C" self))
  (set `self.BackWidget` _returnvalue_9)
  (`UserWidget.AddToViewport` _returnvalue_9 2)
  (`Widget.SetRenderOpacity` _returnvalue_9 0.0)
  (`Widget.SetVisibility` _returnvalue_9 "HitTestInvisible")
  (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_HudButton.Glyph` _returnvalue_9) "<")
  (bind _outactors (`GameplayStatics.GetAllActorsWithTag` "Cam.Hero"))
  (for _array_element _outactors
    (set `self.HeroCam` _array_element)
    (set `self.HeroLoc0` (`self.K2_GetActorLocation` _array_element))
    (set `self.HeroRot0` (`self.K2_GetActorRotation` _array_element)))
  (bind _outactors_2 (`GameplayStatics.GetAllActorsWithTag` "Cam.Open"))
  (for _array_element_2 _outactors_2
    (set `self.OpenCam` _array_element_2)
    (set `self.OpenLoc0` (`self.K2_GetActorLocation` _array_element_2))
    (set `self.OpenRot0` (`self.K2_GetActorRotation` _array_element_2)))
  (`self.GoToView` "Cam.Hero")
  (`KismetSystemLibrary.Delay` 1.5)
  (`self.GoToView` "Cam.Dial" 2.5)
  (`KismetSystemLibrary.Delay` 2.2)
  (`self.ShowCaption` "Bring the sixth hour beneath the mark, and set the jewel upon it." 10.0))

(event `GoToView`
  (params (Tag :type Name) (Blend :type "Float (single-precision)"))
  (if (and (not (`self.Inspecting`)) (>= (`GameplayStatics.GetTimeSeconds`) (`self.ViewLock`)))
    (set `self.Reading` false)
    (set `self.ViewTag` Tag)
    (if (!= Tag "Cam.Back")
      (set `self.InHand` "None"))
    (bind _outactors (`GameplayStatics.GetAllActorsWithTag` Tag))
    (for _array_element _outactors
      (`self.SetViewTargetWithBlend` _array_element Blend "VTBlend_EaseInOut" 2.0))))

(event `GoSide`
  (params (P :type "Vector Structure") (Box :type Boolean) (Letter :type Boolean))
  (bind _tag (`self.ViewFor` P Box Letter))
  (if (== _tag "Cam.Letter")
    (if (!= (`self.ViewTag`) "Cam.Letter")
      (`self.GoToView` "Cam.Letter" 1.4))
    (`self.ReadLetter`)
    (elif (or (== _tag "None") (== _tag (`self.ViewTag`)) (and (== _tag "Cam.Dial") (== (`self.ViewTag`) "Cam.Close")) (and (== _tag "Cam.Top") (== (`self.ViewTag`) "Cam.Maze")))
      _
      (elif (== _tag "Cam.Orrery")
        (`self.OrreryView`)
        (else
          (`self.GoToView` _tag 1.4))))))

(event `ReadLetter`
  (if (and (== (`self.ViewTag`) "Cam.Letter") (not (`self.GlassOn`)) (not (`self.Inspecting`)) (not (`self.Lifting`)) (not (`self.Ended`)) (not (`self.Reading`)))
    (set `self.Reading` true)
    (`GameplayStatics.PlaySound2D` (`self.HandSound`) 0.3 0.8)))

(event `CloseNote`
  (if (`self.Reading`)
    (set `self.Reading` false)
    (`GameplayStatics.PlaySound2D` (`self.HandSound`) 0.25 0.7)))

(event `PickSide`
  (bind (_hitresult _returnvalue) (`self.GetHitResultUnderCursorByChannel` "TraceTypeQuery1"))
  (bind (_bblockinghit _binitialoverlap _time _distance _location _impactpoint _normal _impactnormal _physmat _hitactor) (`GameplayStatics.BreakHitResult` _hitresult))
  (bind _x (.x _impactpoint))
  (bind _y (.y _impactpoint))
  (if _returnvalue
    (if (`KismetSystemLibrary.IsValid` _hitactor)
      (`self.GoSide` _impactpoint (`self.ActorHasTag` _hitactor "Casket") (or (`self.ActorHasTag` _hitactor "Letter") (and (> _x 24.0) (< _x 48.0) (> _y 7.0) (< _y 27.0) (< (.z _impactpoint) 3.0)))))))

(event `BeginOrbit`
  (bind (_hitresult _returnvalue) (`self.GetHitResultUnderCursorByChannel` "TraceTypeQuery1"))
  (bind (_bblockinghit _binitialoverlap _time _distance _location _impactpoint _normal _impactnormal _physmat _hitactor) (`GameplayStatics.BreakHitResult` _hitresult))
  (if (or (== (`self.ViewTag`) "Cam.Hero") (== (`self.ViewTag`) "Cam.Open"))
    (set `self.Orbit0` (`self.Orbit`))
    (set `self.Orbiting` true)
    (if _returnvalue
      (if (`KismetSystemLibrary.IsValid` _hitactor)
        (if (`self.ActorHasTag` _hitactor "Casket")
          (set `self.Orbiting` false))))
    (if (`self.Orbiting`)
      (set `self.CurrentMouseCursor` "GrabHandClosed"))))

(event `PoseWide`
  (if (`KismetSystemLibrary.IsValid` (`self.HeroCam`))
    (`self.K2_SetActorLocation` (`self.HeroCam`) (`KismetMathLibrary.RotateAngleAxis` (`self.HeroLoc0`) (`self.OrbitShown`) (0.0 0.0 1.0)) false true)
    (`self.K2_SetActorRotation` (`self.HeroCam`) (`KismetMathLibrary.ComposeRotators` (`self.HeroRot0`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`self.OrbitShown`))) false))
  (if (`KismetSystemLibrary.IsValid` (`self.OpenCam`))
    (`self.K2_SetActorLocation` (`self.OpenCam`) (`KismetMathLibrary.RotateAngleAxis` (`self.OpenLoc0`) (`self.OrbitShown`) (0.0 0.0 1.0)) false true)
    (`self.K2_SetActorRotation` (`self.OpenCam`) (`KismetMathLibrary.ComposeRotators` (`self.OpenRot0`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`self.OrbitShown`))) false)))

(event `SetOrbit`
  (params (Deg :type "Float (double-precision)"))
  (set `self.Orbit` Deg)
  (set `self.OrbitShown` Deg)
  (set `self.OrbitDone` Deg)
  (set `self.Orbiting` false)
  (`self.PoseWide`))

(event `StepBack`
  (if (== (`self.ViewTag`) "Cam.Close")
    (`self.GoToView` "Cam.Dial" 1.2)
    (elif (and (== (`self.ViewTag`) "Cam.Maze") (not (`self.LidUp`)))
      (`self.GoToView` "Cam.Top" 1.2)
      (elif (or (== (`self.ViewTag`) "Cam.Signs") (== (`self.ViewTag`) "Cam.SignsDrawer"))
        (`self.SetOrbit` 90.0)
        (elif (== (`self.ViewTag`) "Cam.Back")
          (`self.SetOrbit` 180.0)
          (elif (== (`self.ViewTag`) "Cam.Lock")
            (`self.SetOrbit` -90.0)
            (elif (or (== (`self.ViewTag`) "Cam.Dial") (== (`self.ViewTag`) "Cam.Drawer"))
              (`self.SetOrbit` 0.0)))))))
  (if (`self.LidUp`)
    (`self.GoToView` "Cam.Open" 1.4)
    (else
      (`self.GoToView` "Cam.Hero" 1.4)))
  (if (and (not (`self.WideSaid`)) (not (`self.Inspecting`)) (not (`self.Ended`)) (>= (`GameplayStatics.GetTimeSeconds`) (`self.CaptionUntil`)))
    (set `self.WideSaid` true)
    (`self.ShowCaption` "Drag the bare table to walk round the casket. Click any side of it to lean in." 8.0)))

(event `Key|One`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.StepBack`)))

(event `Key|MouseScrollDown`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.StepBack`)))

(event `Key|MouseScrollUp`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (or (== (`self.ViewTag`) "Cam.Hero") (== (`self.ViewTag`) "Cam.Open"))
      (if (`self.LidUp`)
        (`self.OrreryView`)
        (else
          (`self.GoSide` (`KismetMathLibrary.MakeVector` (.x (`KismetMathLibrary.RotateAngleAxis` (`self.HeroLoc0`) (`self.OrbitShown`) (0.0 0.0 1.0))) (.y (`KismetMathLibrary.RotateAngleAxis` (`self.HeroLoc0`) (`self.OrbitShown`) (0.0 0.0 1.0))) 20.0) true)))
      (elif (== (`self.ViewTag`) "Cam.Dial")
        (`self.GoToView` "Cam.Close" 1.2)
        (elif (and (== (`self.ViewTag`) "Cam.Top") (not (`self.LidUp`)))
          (`self.GoToView` "Cam.Maze" 1.2))))))

(event `Key|H`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.Hint`)))

(event `Key|LeftMouseButton` :consume false
  (params (Key :type "Key Structure"))
  (bind (_locationx _locationy _returnvalue) (`self.GetMousePosition`))
  (bind (_locationx_2 _locationy_2 _returnvalue_2) (`self.GetMousePosition`))
  (:`Pressed`
    (set `self.PressX` _locationx)
    (set `self.PressY` _locationy)
    (set `self.PressLive` (and _returnvalue (not (`self.Inspecting`)) (<= (`self.GlassHot`) 0.5) (<= (`self.WheelHot`) 0.5) (<= (`self.GreatHot`) 0.5) (<= (`self.CrankHot`) 0.5) (<= (`self.HintHot`) 0.5) (<= (`self.BackHot`) 0.5) (not (`self.Reading`))))
    (if (`self.PressLive`)
      (`self.BeginOrbit`))
    (if (`self.Reading`)
      (`self.CloseNote`)
      (elif (> (`self.HintHot`) 0.5)
        (`self.Hint`)
        (elif (> (`self.BackHot`) 0.5)
          (`self.StepBack`)
          (elif (`self.Inspecting`)
            _
            (elif (> (`self.GlassHot`) 0.5)
              (`self.ToggleGlass`)
              (elif (> (`self.WheelHot`) 0.5)
                (`self.TakeInHand` "Wheel")
                (elif (> (`self.GreatHot`) 0.5)
                  (`self.TakeInHand` "Great")
                  (elif (> (`self.CrankHot`) 0.5)
                    (`self.TakeInHand` "Crank"))))))))))
  (:`Released`
    (if (`self.Orbiting`)
      (set `self.Orbiting` false)
      (set `self.CurrentMouseCursor` "Default"))
    (if (and (`self.PressLive`) _returnvalue_2 (not (`self.Lifting`)) (not (`self.Inspecting`)) (< (+ (`KismetMathLibrary.Abs` (- _locationx_2 (`self.PressX`))) (`KismetMathLibrary.Abs` (- _locationy_2 (`self.PressY`)))) 7.0))
      (`self.PickSide`))
    (set `self.PressLive` false)))

(event `LiftDone`
  (set `self.LidUp` true)
  (`KismetSystemLibrary.Delay` 0.6)
  (`self.SetOrbit` 0.0)
  (`self.GoToView` "Cam.Open" 3.0)
  (`KismetSystemLibrary.Delay` 3.2)
  (`self.ShowCaption` "The casket stands open like a lantern. Three small worlds wait inside." 9.0))

(event `ToggleGlass`
  (if (and (`self.HasGlass`) (not (`self.Inspecting`)) (not (`self.Lifting`)) (not (`self.OrreryDone`)))
    (set `self.GlassOn` (not (`self.GlassOn`)))
    (if (`self.GlassOn`)
      (set `self.InHand` "None"))
    (`GameplayStatics.PlaySound2D` (`self.GlassSound`))
    (if (and (`self.GlassOn`) (not (`self.GlassUsed`)))
      (set `self.GlassUsed` true)
      (`self.ShowCaption` "The glass follows your hand. Look at old things through it." 6.0))))

(event `Key|O`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.OrreryView`)))

(event `OrreryView`
  (if (and (`self.LidUp`) (not (`self.Ended`)))
    (`self.GoToView` "Cam.Orrery" 1.6)
    (if (not (`self.OrrerySaid`))
      (set `self.OrrerySaid` true)
      (`self.ShowCaption` "Three worlds on three arms. Each can be pushed around the sun." 8.0))))

(event `GhostsSeen`
  (if (not (`self.GhostSaid`))
    (set `self.GhostSaid` true)
    (`self.ShowCaption` "Through the glass three ghosts hang in the air: each world, where it stood that winter." 9.0)))

(event `FinaleStart`
  (set `self.OrreryDone` true)
  (set `self.GlassOn` false)
  (set `self.ViewLock` 0.0)
  (`self.GoToView` "Cam.Orrery" 1.2)
  (set `self.ViewLock` (+ (`GameplayStatics.GetTimeSeconds`) 5.0))
  (`self.ShowCaption` "Each world stands where it stood that winter. The sun begins to open." 5.0))

(event `StarRisen`
  (set `self.StarUp` true)
  (`self.ShowCaption` "There it is. The first star of every evening, kept in brass." 9.0))

(event `StarTaken`
  (set `self.Ended` true)
  (set `self.GlassOn` false)
  (set `self.ViewLock` (+ (`GameplayStatics.GetTimeSeconds`) 1000000.0))
  (set `self.CaptionUntil` 0.0))

(event `TakeInHand`
  (params (Id :type Name))
  (if (not (or (and (== Id "Wheel") (`self.HasWheel`)) (and (== Id "Great") (`self.HasGreat`)) (and (== Id "Crank") (`self.HasCrank`))))
    _
    (elif (and (== (`self.ViewTag`) "Cam.Back") (`self.BackOpen`) (not (`self.Lifting`)))
      (if (== (`self.InHand`) Id)
        (set `self.InHand` "None")
        (else
          (set `self.InHand` Id)
          (set `self.GlassOn` false)
          (`GameplayStatics.PlaySound2D` (`self.HandSound`) 0.45 1.3)
          (if (== Id "Crank")
            (if (not (`self.CrankSaid`))
              (set `self.CrankSaid` true)
              (`self.ShowCaption` "The crank is in your hand. Its socket is square: offer it to the first wheel." 7.0))
            (elif (`self.HandSaid`)
              _
              (else
                (set `self.HandSaid` true)
                (`self.ShowCaption` "The wheel is in your hand. Offer it to a spindle." 6.0))))))
      (elif (== Id "Wheel")
        (`self.ShowCaption` "Twelve teeth, cut by hand. The bore is worn to fit one spindle and no other." 7.0)
        (elif (== Id "Great")
          (`self.ShowCaption` "Twenty-four teeth in red bronze. Heavy for its size." 7.0)
          (elif (`self.TrainWhole`)
            (`self.ShowCaption` "The square socket is worn bright with use. The first wheel of the train ends in a square to match." 8.0)
            (else
              (`self.ShowCaption` "The square socket is worn bright with use. Someone wound this often." 7.0))))))))

(event `WheelSeated`
  (params (Id :type Name))
  (set `self.InHand` "None")
  (if (== Id "Wheel")
    (set `self.HasWheel` false)
    (set `self.WheelRes` false)
    (set `self.PlacedSmall` true)
    (else
      (set `self.HasGreat` false)
      (set `self.GreatRes` false)
      (set `self.PlacedGreat` true)))
  (if (and (`self.PlacedSmall`) (`self.PlacedGreat`))
    (`KismetSystemLibrary.Delay` 0.9)
    (set `self.TrainWhole` true)
    (if (`self.CrankOn`)
      (`self.ShowCaption` "The train is whole. Now wind the crank: round and round." 8.0)
      (else
        (`self.ShowCaption` "The train is whole. It wants only a hand to drive it." 8.0)))
    (elif (== Id "Wheel")
      (`self.ShowCaption` "The small wheel drops home, and its teeth find their neighbours." 6.0)
      (else
        (`self.ShowCaption` "The great wheel drops home, and its teeth find their neighbours." 6.0)))))

(event `CrankSeated`
  (set `self.InHand` "None")
  (set `self.HasCrank` false)
  (set `self.CrankRes` false)
  (set `self.CrankOn` true)
  (if (and (`self.PlacedSmall`) (`self.PlacedGreat`))
    (`self.ShowCaption` "The crank sits home on its square. Wind it: round and round." 7.0)
    (elif (or (`self.PlacedSmall`) (`self.PlacedGreat`))
      (`self.ShowCaption` "The crank turns the first wheel, but the train is still broken: one spindle stands bare." 8.0)
      (else
        (`self.ShowCaption` "The crank turns the first wheel, but the train is broken in two places." 8.0)))))

(event `LiftStarted`
  (`self.ShowCaption` "Something heavy begins to climb." 4.0))

(event `ItemLifted`
  (params (Line :type Text) (View :type Name) (Id :type Name))
  (set `self.Lifting` true)
  (if (== Id "Glass")
    (set `self.GlassRes` true))
  (if (== Id "Wheel")
    (set `self.WheelRes` true))
  (if (== Id "Great")
    (set `self.GreatRes` true))
  (if (== Id "Crank")
    (set `self.CrankRes` true))
  (`self.ShowCaption` Line 6.5)
  (`self.GoToView` View 0.8))

(event `ItemTaken`
  (params (Id :type Name))
  (set `self.Lifting` false)
  (if (== Id "Glass")
    (set `self.HasGlass` true)
    (if (`KismetSystemLibrary.IsValid` (`self.GlassWidget`))
      (`Widget.SetVisibility` (`self.GlassWidget`) "SelfHitTestInvisible"))
    (elif (== Id "Wheel")
      (set `self.HasWheel` true)
      (if (`KismetSystemLibrary.IsValid` (`self.WheelWidget`))
        (`Widget.SetVisibility` (`self.WheelWidget`) "SelfHitTestInvisible"))
      (elif (== Id "Great")
        (set `self.HasGreat` true)
        (if (`KismetSystemLibrary.IsValid` (`self.GreatWidget`))
          (`Widget.SetVisibility` (`self.GreatWidget`) "SelfHitTestInvisible"))
        (elif (== Id "Crank")
          (set `self.HasCrank` true)
          (if (`KismetSystemLibrary.IsValid` (`self.CrankWidget`))
            (`Widget.SetVisibility` (`self.CrankWidget`) "SelfHitTestInvisible"))
          (else
            (set `self.HasMedallion` true)
            (if (`KismetSystemLibrary.IsValid` (`self.InventoryWidget`))
              (`Widget.SetVisibility` (`self.InventoryWidget`) "SelfHitTestInvisible"))))))))

(event `TrainStiff`
  (if (> (- (`GameplayStatics.GetTimeSeconds`) (`self.StiffAt`)) 9.0)
    (set `self.StiffAt` (`GameplayStatics.GetTimeSeconds`))
    (`self.ShowCaption` "The whole train stirs, and stops. There is weight on it now: more than a finger can shift." 8.0)))

(event `MazeSolved`
  (set `self.MazeDone` true)
  (`self.ShowCaption` "The ball drops, and rolls on, somewhere inside the walls." 4.5)
  (`self.GoToView` "Cam.Back" 2.0))

(event `BackOpened`
  (set `self.BackOpen` true)
  (`self.ShowCaption` "It struck something. On the far side, two doors spring apart." 8.0))

(event `Key|M`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Maze" 1.4)))

(event `Key|Zero`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Back" 1.4)))

(event `SignsSolved`
  (set `self.PinsDown` true)
  (`self.ShowCaption` "Three pins fall, one after another." 7.0)
  (`KismetSystemLibrary.Delay` 1.1)
  (`self.GoToView` "Cam.SignsDrawer" 2.0))

(event `SignsDrawerOpened`
  (set `self.SignsDrawerSeen` true)
  (`self.ShowCaption` "A crank handle, and a great wheel of twenty-four teeth. Their places are elsewhere on the casket." 8.0))

(event `Key|Eight`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Signs" 1.4)))

(event `Key|Nine`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.SignsDrawer" 1.4)))

(event `Key|L`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.ToggleGlass`)))

(event `Key|Seven`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Letter" 1.4)))

(event `KeyUsed`
  (set `self.HasKey` false)
  (set `self.HasMedallion` false)
  (set `self.KeyInLock` true))

(event `LockOpened`
  (set `self.DoorOpen` true)
  (`self.ShowCaption` "The bolt draws back, and the door lets go of its frame." 7.0))

(event `Key|Six`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Lock" 1.4)))

(event `KeyRevealed`
  (set `self.HasKey` true)
  (if (`KismetSystemLibrary.IsValid` (`self.InventoryWidget`))
    (`Image.SetBrushFromTexture` (`/Game/Vesper/UI/WBP_Inventory.ItemIcon` (`self.InventoryWidget`)) (`self.KeyIcon`) false)
    (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_Inventory.ItemName` (`self.InventoryWidget`)) "FOLDING KEY")))

(event `PuzzleSolved`
  (set `self.Solved` true)
  (`self.ShowCaption` "Somewhere beneath the star, a catch lets go." 7.0)
  (`KismetSystemLibrary.Delay` 0.9)
  (`self.GoToView` "Cam.Drawer" 2.0))

(event `Key|Five`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Drawer" 1.4)))

(event `ShowCaption`
  (params (Line :type Text) (Seconds :type "Float (double-precision)"))
  (if (`KismetSystemLibrary.IsValid` (`self.CaptionWidget`))
    (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_Caption.CaptionText` (`self.CaptionWidget`)) Line)
    (set `self.CaptionUntil` (+ (`GameplayStatics.GetTimeSeconds`) Seconds))))

(event `Key|Four`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Close" 1.4)))

(event `Key|Two`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Dial" 1.4)))

(event `Key|Three`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Top" 1.4)))

(fn `OverButton`
  (params (Left :type Boolean))
  (returns (Over :type Boolean))
  (bind (_locationx _locationy _returnvalue) (`self.GetMousePosition`))
  (bind _sizex (`self.GetViewportSize`))
  (bind _returnvalue_2 (`WidgetLayoutLibrary.GetViewportScale`))
  (if (`local.Left`)
    (return (and _returnvalue (>= _locationy (* 18.0 _returnvalue_2)) (<= _locationy (* 64.0 _returnvalue_2)) (>= _locationx (* 18.0 _returnvalue_2)) (<= _locationx (* 64.0 _returnvalue_2))))
    (else
      (return (and _returnvalue (>= _locationy (* 18.0 _returnvalue_2)) (<= _locationy (* 64.0 _returnvalue_2)) (>= _locationx (- (`KismetMathLibrary.Conv_IntToDouble` _sizex) (* 64.0 _returnvalue_2))) (<= _locationx (- (`KismetMathLibrary.Conv_IntToDouble` _sizex) (* 18.0 _returnvalue_2))))))))

(fn `OverItem`
  (params (Id :type Name))
  (returns (Over :type Boolean))
  (bind (_locationx _locationy _returnvalue) (`self.GetMousePosition`))
  (bind _returnvalue_2 (`Widget.GetCachedGeometry` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.GlassWidget`))))
  (bind (_x _y) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_2 (`KismetMathLibrary.MakeVector2D` 0.0))))
  (bind (_x_2 _y_2) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_2 (`SlateBlueprintLibrary.GetLocalSize` _returnvalue_2))))
  (bind _returnvalue_3 (`Widget.GetCachedGeometry` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.WheelWidget`))))
  (bind (_x_3 _y_3) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_3 (`KismetMathLibrary.MakeVector2D` 0.0))))
  (bind (_x_4 _y_4) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_3 (`SlateBlueprintLibrary.GetLocalSize` _returnvalue_3))))
  (bind _returnvalue_4 (`Widget.GetCachedGeometry` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.GreatWidget`))))
  (bind (_x_5 _y_5) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_4 (`KismetMathLibrary.MakeVector2D` 0.0))))
  (bind (_x_6 _y_6) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_4 (`SlateBlueprintLibrary.GetLocalSize` _returnvalue_4))))
  (bind _returnvalue_5 (`Widget.GetCachedGeometry` (`/Game/Vesper/UI/WBP_Inventory.ItemSlot` (`self.CrankWidget`))))
  (bind (_x_7 _y_7) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_5 (`KismetMathLibrary.MakeVector2D` 0.0))))
  (bind (_x_8 _y_8) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _returnvalue_5 (`SlateBlueprintLibrary.GetLocalSize` _returnvalue_5))))
  (if (and (== (`local.Id`) "Glass") (`KismetSystemLibrary.IsValid` (`self.GlassWidget`)))
    (return (and _returnvalue (>= _locationx _x) (<= _locationx _x_2) (>= _locationy _y) (<= _locationy _y_2)))
    (elif (and (== (`local.Id`) "Wheel") (`KismetSystemLibrary.IsValid` (`self.WheelWidget`)))
      (return (and _returnvalue (>= _locationx _x_3) (<= _locationx _x_4) (>= _locationy _y_3) (<= _locationy _y_4)))
      (elif (and (== (`local.Id`) "Great") (`KismetSystemLibrary.IsValid` (`self.GreatWidget`)))
        (return (and _returnvalue (>= _locationx _x_5) (<= _locationx _x_6) (>= _locationy _y_5) (<= _locationy _y_6)))
        (elif (and (== (`local.Id`) "Crank") (`KismetSystemLibrary.IsValid` (`self.CrankWidget`)))
          (return (and _returnvalue (>= _locationx _x_7) (<= _locationx _x_8) (>= _locationy _y_7) (<= _locationy _y_8)))
          (else
            (return false)))))))

(fn `SlotOffset`
  (params (Id :type Name))
  (returns (Y :type "Float (double-precision)"))
  (locals (N :type "Float (double-precision)") (I :type "Float (double-precision)"))
  (set `local.N` (+ (+ (+ (select `bool` (`self.GlassRes`) :`true` 1.0) (select `bool` (`self.WheelRes`) :`true` 1.0)) (select `bool` (`self.GreatRes`) :`true` 1.0)) (select `bool` (`self.CrankRes`) :`true` 1.0)))
  (if (== (`local.Id`) "Glass")
    (set `local.I` 0.0)
    (elif (== (`local.Id`) "Wheel")
      (set `local.I` (select `bool` (`self.GlassRes`) :`true` 1.0))
      (elif (== (`local.Id`) "Great")
        (set `local.I` (+ (select `bool` (`self.GlassRes`) :`true` 1.0) (select `bool` (`self.WheelRes`) :`true` 1.0)))
        (elif (== (`local.Id`) "Crank")
          (set `local.I` (+ (+ (select `bool` (`self.GlassRes`) :`true` 1.0) (select `bool` (`self.WheelRes`) :`true` 1.0)) (select `bool` (`self.GreatRes`) :`true` 1.0)))
          (else
            (set `local.I` (* (- (`local.N`) 1.0) 0.5)))))))
  (return (* (- (`local.I`) (* (- (`local.N`) 1.0) 0.5)) 108.0)))

(fn `UserConstructionScript`)

(fn `ViewFor`
  (params (P :type "Vector Structure") (Box :type Boolean) (Letter :type Boolean))
  (returns (Tag :type Name))
  (bind _x (.x (`local.P`)))
  (bind _y (.y (`local.P`)))
  (bind _z (.z (`local.P`)))
  (if (`local.Letter`)
    (return "Cam.Letter")
    (elif (not (`local.Box`))
      (return "None")
      (elif (and (`self.LidUp`) (> _z 34.0))
        (return "None")
        (elif (and (`self.LidUp`) (> _z 20.0) (< (`KismetMathLibrary.Abs` _x) 19.0) (< (`KismetMathLibrary.Abs` _y) 19.0))
          (return "Cam.Orrery")
          (elif (and (not (`self.LidUp`)) (>= _z 32.8))
            (return "Cam.Top")
            (elif (>= (`KismetMathLibrary.Abs` _y) (`KismetMathLibrary.Abs` _x))
              (if (< _y 0.0)
                (return "Cam.Back")
                (elif (and (`self.Solved`) (< _z 13.0))
                  (return "Cam.Drawer")
                  (else
                    (return "Cam.Dial"))))
              (elif (> _x 0.0)
                (return "Cam.Lock")
                (elif (and (`self.PinsDown`) (< _z 13.0))
                  (return "Cam.SignsDrawer")
                  (else
                    (return "Cam.Signs")))))))))))
